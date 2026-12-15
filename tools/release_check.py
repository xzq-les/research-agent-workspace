"""Audit the proposed Git contents, history and application bundle."""

import argparse
from pathlib import Path, PurePosixPath
import re
import subprocess
from xml.etree import ElementTree
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ROOT_ENTRIES = {
    ".gitattributes", ".gitignore", "AGENTS.md", "CHANGELOG.md", "CONTRIBUTING.md",
    "LICENSE", "README.md", "README_zh-CN.md", "ROADMAP.md", "SECURITY.md",
}
DIR_ENTRIES = {
    "docs": {".md"}, "src": {".py"}, "examples": {".py"}, "tests": {".py"}, "tools": {".py"},
}
GITHUB_ENTRIES = {
    ".github/workflows/check.yml", ".github/pull_request_template.md", ".github/ISSUE_TEMPLATE/bug.md",
    ".github/ISSUE_TEMPLATE/feature.md", ".github/ISSUE_TEMPLATE/trial-feedback.md",
}
SVG_ENTRIES = {"docs/media/logo.svg", "docs/media/terminal-demo.svg"}
SVG_TAGS = {"svg", "title", "desc", "rect", "path", "circle", "g", "text"}
SVG_ATTRIBUTES = {
    "width", "height", "viewBox", "role", "x", "y", "rx", "cx", "cy", "r", "d", "fill",
    "stroke", "stroke-width", "stroke-linejoin", "stroke-linecap", "font-family",
    "font-size", "font-weight",
}
SVG_NS = "{http://www.w3.org/2000/svg}"
PROJECT_IDENTITY = "Research Agent Workspace <" + "@".join(("maintainers", "example.invalid")) + ">"
PATTERNS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "token-shaped text": r"\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{25,}|AKIA[A-Z0-9]{16})\b",
    "literal credential": r"(?im)\b(?:api[_-]?key|token|password|secret)\s*[:=]\s*[\"'][A-Za-z0-9_./+=-]{12,}[\"']",
    "machine path": r"(?i)\b[A-Z]:[\\/]+[^\s'\"`<>()]+|/(?:Users|home|mnt|Volumes)/[^\s/'`]+",
    "email address": r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def public_name(name: str) -> bool:
    path = PurePosixPath(name)
    if name in ROOT_ENTRIES or name in GITHUB_ENTRIES or name in SVG_ENTRIES:
        return True
    if len(path.parts) < 2 or any(part.startswith(".") for part in path.parts):
        return False
    return path.suffix in DIR_ENTRIES.get(path.parts[0], ())


def sensitive_lines(value: str, label: str) -> list[str]:
    return [
        f"{label}:{value.count(chr(10), 0, match.start()) + 1}: {kind}"
        for kind, pattern in PATTERNS.items() for match in re.finditer(pattern, value)
    ]


def scan_svg(value: str, label: str) -> list[str]:
    if len(value) > 50000 or re.search(r"<[!?]", value):
        return [f"{label}: unsupported SVG declarations or size"]
    try:
        root = ElementTree.fromstring(value)
    except ElementTree.ParseError:
        return [f"{label}: invalid SVG"]
    if root.tag != SVG_NS + "svg":
        return [f"{label}: invalid SVG root"]
    for node in root.iter():
        if not node.tag.startswith(SVG_NS) or node.tag.removeprefix(SVG_NS) not in SVG_TAGS:
            return [f"{label}: unapproved SVG element"]
        for attribute, content in node.attrib.items():
            if attribute not in SVG_ATTRIBUTES or not re.fullmatch(r"[a-zA-Z0-9 #,().%+\-]+", content):
                return [f"{label}: unapproved SVG attribute or external resource"]
            if attribute in {"fill", "stroke"} and not re.fullmatch(r"none|#[a-fA-F0-9]{3,8}", content):
                return [f"{label}: unapproved SVG paint value"]
    return sensitive_lines("\n".join(root.itertext()), label + " (decoded text)")


def scan_blob(name: str, blob: bytes, label: str) -> list[str]:
    if b"\0" in blob:
        return [f"Binary data in source allowlist: {label}"]
    try:
        value = blob.decode("utf-8")
    except UnicodeDecodeError:
        return [f"Invalid UTF-8: {label}"]
    findings = sensitive_lines(value, label)
    if name in SVG_ENTRIES:
        findings.extend(scan_svg(value, label))
    return findings


def valid_entry(mode: str, name: str) -> bool:
    return mode in {"100644", "100755"} and public_name(name) and not sensitive_lines(name, "path")


def scan_index() -> tuple[dict[str, bytes], list[str]]:
    blobs = {}
    issues = []
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        mode, oid, stage = meta.decode("ascii").split()
        name = raw_name.decode("utf-8")
        if stage != "0" or not valid_entry(mode, name):
            issues.append(f"Unsupported release entry for blob {oid[:12]}")
            continue
        blob = git("cat-file", "blob", oid)
        blobs[name] = blob
        issues.extend(scan_blob(name, blob, name))
    if not blobs:
        issues.append("Git index has no files to scan")
    return blobs, issues


def scan_commit_text(raw: bytes, label: str, identities: set[str]) -> list[str]:
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return [f"{label}: invalid UTF-8 commit metadata"]
    header, _, message = text.partition("\n\n")
    findings = sensitive_lines(message, label + " message")
    found = set()
    for line in header.splitlines():
        if line.startswith(("author ", "committer ")):
            field, identity = line.split(" ", 1)
            if identity.rsplit(" ", 2)[0] not in identities:
                findings.append(f"{label}: unapproved {field} identity")
            found.add(field)
        elif line.startswith(("gpgsig ", "mergetag ", " ")):
            findings.append(f"{label}: review signed or embedded metadata manually")
    if found != {"author", "committer"}:
        findings.append(f"{label}: missing author or committer metadata")
    return findings


def scan_history(identities: set[str]) -> tuple[int, int, list[str]]:
    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        return 0, 0, ["History audit requires a complete clone"]
    commits = git("rev-list", "--all", "--reflog").decode("ascii").splitlines()
    checked = set()
    issues = []
    for commit in commits:
        ref = commit[:12]
        issues.extend(scan_commit_text(git("cat-file", "commit", commit), ref, identities))
        for entry in git("ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
            if not entry:
                continue
            meta, raw_name = entry.split(b"\t", 1)
            mode, kind, oid = meta.decode("ascii").split()
            name = raw_name.decode("utf-8")
            if kind != "blob" or not valid_entry(mode, name):
                issues.append(f"{ref}: unsupported history entry {oid[:12]}")
                continue
            key = (name, oid)
            if key not in checked:
                checked.add(key)
                issues.extend(scan_blob(name, git("cat-file", "blob", oid), f"{ref}/{name}"))
    return len(commits), len(checked), issues


def check_bundle(app: Path, blobs: dict[str, bytes]) -> list[str]:
    source = {name[4:]: blob for name, blob in blobs.items() if name.startswith("src/")}
    source["LICENSE"] = blobs["LICENSE"]
    with zipfile.ZipFile(app) as archive:
        members = archive.namelist()
        if len(members) != len(source) or set(members) != set(source):
            return ["Archive files do not exactly match the tracked runtime and license"]
        return [
            f"Bundle content differs from staged source: {name}"
            for name, expected in source.items()
            if archive.read(name) != expected.replace(b"\r\n", b"\n")
        ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", type=Path)
    parser.add_argument("--history", action="store_true", help="check every reachable and reflog commit")
    parser.add_argument("--allow-identity", action="append", default=[], help="additional reviewed Git Name <email>")
    args = parser.parse_args()
    blobs, issues = scan_index()
    if args.app and not issues:
        issues += check_bundle(args.app, blobs)
    if args.history:
        count, revisions, history_issues = scan_history({PROJECT_IDENTITY, *args.allow_identity})
        issues += history_issues
        print(f"Checked {count} commits and {revisions} distinct file revisions.")
    if issues:
        print("\n".join(issues))
        raise SystemExit(1)
    print(f"Scanned {len(blobs)} tracked UTF-8 files" + (" and verified application members." if args.app else "."))
