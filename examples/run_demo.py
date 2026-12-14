"""Run the fictional reading-time study with separate CLI processes."""

import argparse
import csv
import json
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile


def demo(app: Path) -> dict:
    scratch = Path(__file__).resolve().parents[1] / ".local"
    scratch.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="demo-", dir=scratch))

    def cli(*args):
        command = [sys.executable, "-I", "-B", str(app), "--root", str(root), *args]
        return json.loads(subprocess.check_output(command, cwd=root))

    cli("init")
    (root / ".raws/context.md").write_text(
        "# Fictional reading-time study\n\nCalculate the mean of three invented durations.\n", encoding="utf-8",
    )
    (root / "raw").mkdir()
    source = root / "raw/reading.csv"
    source.write_text("session,minutes\nfiction-1,6\nfiction-2,8\nfiction-3,10\n", encoding="utf-8")
    cli("asset", "add", "raw/reading.csv", "--kind", "raw", "--access", "synthetic")
    plan = cli("begin", "--agent", "Analyst", "--goal", "Summarize synthetic durations", "--", "note.md")
    with source.open(encoding="utf-8", newline="") as stream:
        durations = [int(row["minutes"]) for row in csv.DictReader(stream)]
    draft = root / plan["files"][0]["stage"]
    draft.write_text(f"# Fictional study\n\nMean reading time: {statistics.mean(durations)} min.\n", encoding="utf-8")
    first = cli("publish", plan["id"], "--agent", "Analyst", "note.md")
    cli("finish", plan["id"], "--agent", "Analyst", "--summary", "Computed mean", "--handoff", "Verify sample count")
    follow = cli("begin", "--agent", "Verifier", "--after", plan["id"], "--goal", "Record sample count", "--", "note.md")
    state = cli("resume", follow["id"])
    work = root / follow["files"][0]["stage"]
    with work.open("a", encoding="utf-8") as stream:
        stream.write(f"Number of synthetic observations: {len(durations)}.\n")
    second = cli("publish", follow["id"], "--agent", "Verifier", "note.md")
    cli("finish", follow["id"], "--agent", "Verifier", "--summary", "Verified count")
    cli("review", follow["id"], "--reviewer", "LabPeer", "--verdict", "approved", "--notes", "Checked the mean and count")
    cli("asset", "add", "note.md", "--kind", "manuscript", "--access", "synthetic",
        "--method", "Read the CSV, compute the arithmetic mean, and count its rows", "--input", "raw/reading.csv")
    verification = cli("asset", "verify")
    return {
        "synthetic": True,
        "workspace": ".local/" + root.name,
        "read_predecessor_handoff": state["predecessor"]["handoff"],
        "linked_versions": second["before"] == first["after"],
        "results": (root / "note.md").read_text(encoding="utf-8"),
        "assets_verified": verification["checked"],
        "active_locks": len(cli("locks")["locks"]),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path, help="path to a built raws.pyz")
    print(json.dumps(demo(parser.parse_args().app.resolve()), indent=2))
