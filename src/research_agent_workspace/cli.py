"""Command-line interface. State and results are local UTF-8 JSON."""

import argparse
import json
from pathlib import Path
import sqlite3
import sys

from . import __version__, assets
from .files import WorkspaceError
from .workspace import Workspace


INSTRUCTIONS = """# Shared research workspace

Open this project locally. Run `raws resume` before each task and read its shared
context and handoff. Keep confidential material out of hosted model prompts.
Run `raws begin --agent YOUR_LABEL --goal "action" -- [file ...]` for a write task.
Edit only the returned stage paths. Run `raws publish TASK --agent YOUR_LABEL FILE`
for each declared file, then record the result with `raws finish TASK --agent
YOUR_LABEL --summary "result" --handoff "next steps"`. Inspect `raws locks` when
blocked. Keep original observations in `raw/` and use `raws asset add` for provenance.
"""


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="raws", description="Research Agent Workspace")
    top.add_argument("--version", action="version", version=__version__)
    top.add_argument("--root", type=Path, default=Path.cwd(), help="exact workspace root; defaults to cwd")
    actions = top.add_subparsers(dest="action", required=True)
    actions.add_parser("init", help="initialize local workspace state")
    actions.add_parser("instructions", help="print instructions suitable for an agent rule file")
    begin = actions.add_parser("begin", help="claim a task and stage its files")
    begin.add_argument("--agent", required=True)
    begin.add_argument("--goal", required=True)
    begin.add_argument("--after", help="closed predecessor task ID")
    begin.add_argument("files", nargs="*")

    for name, help_text in [
        ("publish", "check and publish one staged file"),
        ("recover", "verify the chosen side of an interrupted publication"),
        ("finish", "record outcome and release task locks"),
    ]:
        command = actions.add_parser(name, help=help_text)
        command.add_argument("task")
        command.add_argument("--agent", required=True)
        if name == "publish":
            command.add_argument("file")
        elif name == "recover":
            command.add_argument("publication")
            command.add_argument("--keep", required=True, choices=("before", "after"))
        else:
            command.add_argument("--outcome", choices=("done", "blocked", "aborted"), default="done")
            command.add_argument("--summary", required=True)
            command.add_argument("--handoff", default="")

    status = actions.add_parser("status", help="list task history and publication events")
    status.add_argument("task", nargs="?")
    status.add_argument("--limit", type=int, default=20, help="0 lists all tasks")
    actions.add_parser("locks", help="show current owners")
    resume = actions.add_parser("resume", help="open shared context, recent tasks and handoff")
    resume.add_argument("task", nargs="?")
    review = actions.add_parser("review", help="record a review scoped to the published bytes")
    review.add_argument("task")
    review.add_argument("--reviewer", required=True)
    review.add_argument("--verdict", required=True, choices=("approved", "changes-requested"))
    review.add_argument("--notes", required=True)
    asset = actions.add_parser("asset", help="register or verify research data, references and outputs")
    functions = asset.add_subparsers(dest="asset_action", required=True)
    add = functions.add_parser("add", help="record current output and optional input fingerprints")
    add.add_argument("file")
    add.add_argument("--kind", choices=assets.KINDS, required=True)
    add.add_argument("--access", choices=assets.ACCESS, default="private")
    add.add_argument("--source", default="")
    add.add_argument("--method", default="")
    add.add_argument("--input", action="append", default=[])
    listing = functions.add_parser("list", help="show latest version of each asset")
    listing.add_argument("--history", action="store_true")
    functions.add_parser("verify", help="check current bytes against recorded versions")
    return top


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.action == "instructions":
        print(INSTRUCTIONS, end="")
        return 0
    workspace = Workspace(args.root)
    try:
        match args.action:
            case "init":
                result = workspace.init()
            case "begin":
                result = workspace.begin(args.agent, args.goal, args.files, args.after)
            case "publish":
                result = workspace.publish(args.task, args.agent, args.file)
            case "recover":
                result = workspace.recover(args.task, args.agent, args.publication, args.keep)
            case "finish":
                result = workspace.finish(args.task, args.agent, args.outcome, args.summary, args.handoff)
            case "status":
                if args.limit < 0:
                    raise WorkspaceError("Limit must be non-negative")
                result = workspace.status(args.task, args.limit)
            case "locks":
                result = workspace.locks()
            case "resume":
                result = workspace.resume(args.task)
            case "review":
                result = workspace.review(args.task, args.reviewer, args.verdict, args.notes)
            case "asset":
                if args.asset_action == "add":
                    result = assets.register(workspace, args.file, args.kind, args.access, args.source, args.method, args.input)
                elif args.asset_action == "list":
                    result = assets.inventory(workspace, args.history)
                else:
                    result = assets.verify(workspace)
    except (OSError, WorkspaceError, sqlite3.Error, UnicodeError) as error:
        print(f"raws: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return int(args.action == "asset" and args.asset_action == "verify" and not result["ok"])
