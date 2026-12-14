"""Check Git index blobs and, optionally, the exact public application bundle."""

import argparse
from pathlib import Path, PurePosixPath
import re
import subprocess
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
}
PATTERNS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "token-shaped text": r"\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{20,}|sk-(?:proj-)?[A-Za-z0-9_-]{25,}|AKIA[A-Z0-9]{16})\b",
    "literal credential": r"(?im)\b(?:api[_-]?key|token|password|secret)\s*[:=]\s*[\"'][A-Za-z0-9_./+=-]{12,}[\"']",
    "machine path": r"(?i)\b[A-Z]:[\\/]+(?:[^\s\\/]+[\\/])+|/(?:Users|home|mnt)/[^\s/'`]+/",
    "email address": r"(?i)\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b",
}


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def public_name(name: str) -> bool:
    path = PurePosixPath(name)
    if name in ROOT_ENTRIES or name in GITHUB_ENTRIES:
        return True
    if len(path.parts) < 2 or any(part.startswith(".") for part in path.parts):
        return False
    return path.suffix in DIR_ENTRIES.get(path.parts[0], ())


def scan_index() -> tuple[dict[str, bytes], list[str]]:
    blobs = {}
    issues = []
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        mode, oid, stage = meta.decode("ascii").split()
        name = raw_name.decode("utf-8")
        if mode not in {"100644", "100755"} or stage != "0" or not public_name(name):
            issues.append(f"Unsupported release entry: {name}")
            continue
        blob = git("cat-file", "blob", oid)
        blobs[name] = blob
        if b"\0" in blob:
            issues.append(f"Binary data in source allowlist: {name}")
            continue
        try:
            value = blob.decode("utf-8")
        except UnicodeDecodeError:
            issues.append(f"Invalid UTF-8: {name}")
            continue
        for label, pattern in PATTERNS.items():
            for match in re.finditer(pattern, value):
                line = value.count("\n", 0, match.start()) + 1
                issues.append(f"{name}:{line}: {label}")
    if not blobs:
        issues.append("Git index has no files to scan")
    return blobs, issues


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
    args = parser.parse_args()
    blobs, issues = scan_index()
    if args.app and not issues:
        issues += check_bundle(args.app, blobs)
    if issues:
        print("\n".join(issues))
        raise SystemExit(1)
    print(f"Scanned {len(blobs)} tracked UTF-8 files" + (" and verified application members." if args.app else "."))
