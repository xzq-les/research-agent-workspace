"""Run the fictional reading-time study with separate CLI processes."""

import argparse
import csv
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


def demo(app: Path) -> tuple[dict, list[str]]:
    scratch = Path(__file__).resolve().parents[1] / ".local"
    scratch.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="demo-", dir=scratch))

    def cli(*args, reject=False):
        command = [sys.executable, "-I", "-B", str(app), "--root", str(root), *args]
        result = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=30)
        if reject and result.returncode == 1:
            return result.stderr.strip()
        if reject or result.returncode:
            raise RuntimeError(f"Unexpected {args[0]} result: {result.returncode}")
        return json.loads(result.stdout)

    transcript = []

    def trace(command, result):
        transcript.extend((f"$ raws {command}", result))

    cli("init")
    (root / ".raws/context.md").write_text(
        "# Fictional reading-time study\n\nCalculate the mean of three invented durations.\n", encoding="utf-8",
    )
    (root / "raw").mkdir()
    source = root / "raw/reading.csv"
    source.write_text("session,minutes\nfiction-1,6\nfiction-2,8\nfiction-3,10\n", encoding="utf-8", newline="\n")
    cli("asset", "add", "raw/reading.csv", "--kind", "raw", "--access", "synthetic")
    plan = cli("begin", "--agent", "Analyst", "--goal", "Summarize synthetic durations", "--", "note.md")
    trace("begin --agent Analyst … note.md", f"{plan['state']} · staged {plan['files'][0]['path']}")
    with source.open(encoding="utf-8", newline="") as stream:
        durations = [int(row["minutes"]) for row in csv.DictReader(stream)]
    draft = root / plan["files"][0]["stage"]
    draft.write_text(f"# Fictional study\n\nMean reading time: {statistics.mean(durations)} min.\n", encoding="utf-8", newline="\n")
    first = cli("publish", plan["id"], "--agent", "Analyst", "note.md")
    trace("publish ANALYST_TASK --agent Analyst note.md", f"{first['state']} · sha256 {first['after']['sha256'][:12]}…")
    first_closed = cli("finish", plan["id"], "--agent", "Analyst", "--summary", "Computed mean", "--handoff", "Verify sample count")
    trace("finish ANALYST_TASK --agent Analyst …", f"{first_closed['state']} · handoff: {first_closed['handoff']}")
    follow = cli("begin", "--agent", "Verifier", "--after", plan["id"], "--goal", "Record sample count", "--", "note.md")
    state = cli("resume", follow["id"])
    trace("resume VERIFIER_TASK", f"predecessor handoff: {state['predecessor']['handoff']}")
    work = root / follow["files"][0]["stage"]
    with work.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(f"Number of synthetic observations: {len(durations)}.\n")
    target = root / "note.md"
    with target.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write("External edit: durations are fictional.\n")
    external_bytes = target.read_bytes()
    rejection = cli("publish", follow["id"], "--agent", "Verifier", "note.md", reject=True)
    if "Conflict: file bytes changed after claim: note.md" not in rejection or target.read_bytes() != external_bytes:
        raise RuntimeError("Conflict safeguard did not preserve the external file")
    trace("publish VERIFIER_TASK --agent Verifier note.md", rejection.removeprefix("raws: "))
    blocked = cli("finish", follow["id"], "--agent", "Verifier", "--outcome", "blocked",
                  "--summary", "Found an external edit", "--handoff", "Reclaim from the current baseline")
    trace("finish VERIFIER_TASK --agent Verifier --outcome blocked …",
          f"{blocked['state']} · external edit preserved")
    retry = cli("begin", "--agent", "Verifier", "--after", follow["id"], "--goal", "Merge verified count", "--", "note.md")
    trace("begin --agent Verifier --after VERIFIER_TASK … note.md",
          f"{retry['state']} · staged the current file")
    retry_copy = root / retry["files"][0]["stage"]
    with retry_copy.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(f"Number of synthetic observations: {len(durations)}.\n")
    second = cli("publish", retry["id"], "--agent", "Verifier", "note.md")
    trace("publish RETRY_TASK --agent Verifier note.md", f"{second['state']} · sha256 {second['after']['sha256'][:12]}…")
    cli("finish", retry["id"], "--agent", "Verifier", "--summary", "Merged verified count")
    cli("review", retry["id"], "--reviewer", "LabPeer", "--verdict", "approved", "--notes", "Checked the mean and count")
    cli("asset", "add", "note.md", "--kind", "manuscript", "--access", "synthetic",
        "--method", "Read the CSV, compute the arithmetic mean, and count its rows", "--input", "raw/reading.csv")
    verification = cli("asset", "verify")
    asset_list = cli("asset", "list")["assets"]
    derived = next(asset for asset in asset_list if asset["path"] == "note.md")
    trace("asset verify", f"ok: {verification['ok']} · {verification['checked']} assets · input: {derived['inputs'][0]['path']}")
    final = cli("status", "--limit", "0")["tasks"]
    locks = len(cli("locks")["locks"])
    state_counts = {state: sum(task["state"] == state for task in final) for state in ("done", "blocked")}
    trace("status --limit 0 && raws locks", f"{state_counts['done']} done · {state_counts['blocked']} blocked · {locks} active locks")
    final_copy = target.read_bytes()
    if (
        not verification["ok"] or state_counts != {"done": 2, "blocked": 1} or locks
        or not final_copy.startswith(external_bytes)
        or derived["version"] != second["after"]
        or follow["files"][0]["baseline"] != first["after"]
        or retry["files"][0]["baseline"] != second["before"]
    ):
        raise RuntimeError("Final handoff, provenance or lock verification failed")
    return {
        "synthetic": True,
        "workspace": ".local/" + root.name,
        "read_predecessor_handoff": state["predecessor"]["handoff"],
        "initial_handoff_version_verified": follow["files"][0]["baseline"] == first["after"],
        "rebased_version_verified": retry["files"][0]["baseline"] == second["before"],
        "conflict_exit_code": 1,
        "external_edit_preserved": True,
        "results": final_copy.decode("utf-8"),
        "assets_verified": verification["checked"],
        "provenance_input": derived["inputs"][0]["path"],
        "task_states": state_counts,
        "active_locks": locks,
    }, transcript


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path, help="path to a built raws.pyz")
    parser.add_argument("--transcript", action="store_true", help="print a compact, path-safe terminal transcript")
    args = parser.parse_args()
    result, transcript = demo(args.app.resolve())
    if args.transcript:
        sys.stdout.reconfigure(encoding="utf-8")
        print("\n".join(transcript))
    else:
        print(json.dumps(result, indent=2))
