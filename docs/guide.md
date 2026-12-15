# Local workspace guide

## Install and initialize

Check that `python --version` reports 3.11 or higher and that `python -c "import sqlite3"` succeeds. Build the application with `python tools/build.py`, or [download `raws.pyz` from v0.1.0](https://github.com/xzq-les/research-agent-workspace/releases/tag/v0.1.0) and check it against the attached `SHA256SUMS.txt`. Run the file with Python. The bundle contains the application and license. A fresh virtual environment can run it without installing packages.

Pick an explicit local folder. Keep one active workspace root per agent session. If you use Git in the study folder, include `.raws/` and your private data directories in that repository's ignore rules before staging any files. `init` does not edit agent configuration or Git settings.

On Windows, keep the workspace and source extraction path short. A deeply nested directory can cause `WinError 206` because v0.1.0 creates nested working copies. Retry in a fresh workspace under a shorter path and preserve any existing work.

The examples below spell out the cross-platform Python invocation. Run them from the source repository, or use an absolute path to the application. Replace sample task IDs with those printed by `begin`.

```console
python .local/dist/raws.pyz --root .local/study init
python .local/dist/raws.pyz --root .local/study resume
python .local/dist/raws.pyz --root .local/study begin --agent Analyst --goal "Write a fictional summary" -- notes/summary.md
```

Edit the returned path under `.local/study/.raws/tasks/`, keeping the original target closed during publication. For a new file, create it at the stage path. For an existing file, start with the staged copy. The JSON includes version information and relative paths, so clients can avoid embedding machine-specific paths in shared notes.

```console
python .local/dist/raws.pyz --root .local/study publish TASK_ID --agent Analyst notes/summary.md
python .local/dist/raws.pyz --root .local/study finish TASK_ID --agent Analyst --summary "Published the summary" --handoff "Review the source counts"
python .local/dist/raws.pyz --root .local/study begin --agent Verifier --after TASK_ID --goal "Check the counts" -- notes/summary.md
python .local/dist/raws.pyz --root .local/study resume FOLLOW_UP_ID
```

Confirm that `resume` includes the predecessor and its handoff. In the second task's stage file, append a line of your choice. Then run:

```console
python .local/dist/raws.pyz --root .local/study publish FOLLOW_UP_ID --agent Verifier notes/summary.md
python .local/dist/raws.pyz --root .local/study finish FOLLOW_UP_ID --agent Verifier --summary "Checked the counts"
python .local/dist/raws.pyz --root .local/study status --limit 0
python .local/dist/raws.pyz --root .local/study locks
```

The final report should show both tasks as `done` and an empty lock list.

Use `status TASK_ID` for full task history and `locks` for ownership. A reviewer may run `review TASK_ID --reviewer LabPeer --verdict approved --notes "Checked the reported counts"` after reading the file. The system records the verdict, reviewer label and matching output versions. The review command has no access to a model and does not assess the content.

## Register evidence

Store original observations under `raw/`. Register them with `asset add raw/table.csv --kind raw --access synthetic` after creating a synthetic fixture, or choose the correct access label for your own study. A real literature file can be registered with `--kind literature --source` and an actual locator. Choose private when unsure. Register an output with `asset add notes/summary.md --kind manuscript --input raw/table.csv --method "Compute the arithmetic mean from the CSV"`. For an analysis script, include its path as another `--input`. Run `asset list --history` to see versions and `asset verify` to detect drift. Saving the stated method and inputs supports rerunning the work manually.

## Interrupted publication

1. Use `status TASK_ID` to identify the prepared publication, its candidate and any preimage. Ensure the publishing process has exited and close other editors. Preserve the actual current file if it contains independent edits.
2. Compare the hashes. If the target contains the expected output, run `recover TASK_ID PUBLICATION_ID --agent Analyst --keep after`. If it already matches the earlier version, use `--keep before`. For a newly created path, the earlier state is absence of that path.
3. For an incomplete file, inspect and back up any independent content. Restore the selected preimage or candidate from the task's recovery directory while the workspace is otherwise idle, then run the matching `recover` command. A POSIX process interruption immediately after a successful hard link can leave the private `install` entry beside the stored candidate. After confirming it is the extra link to the intended target, remove that **private entry** before running recovery.
4. Close the task with the appropriate `finish --outcome`. Use `blocked` when a claimed file remains unpublished. Retain the task's logs and copies until you have verified the outcome.

If another editor saved over the baseline before publication, the command leaves the competing version in place. Keep your stage, close the old task as blocked, and open a new task on the current baseline before merging. Close both the original and the work copy in Office when applicable. Individual publication commands return an error when Windows sharing or an Office owner marker prevents access.

## Tool adapters

- **Codex** Open the study folder as a local project or start the CLI from that directory. Add the output of `instructions` to its `AGENTS.md` and replace the sample prefix with `python <app-path>/raws.pyz --root <study-path>`.
- **Antigravity** Open the same study folder in Local mode and keep it as the only active folder for this project. In a fresh session, verify the actual terminal directory before running the same launcher and root. Read the preceding task with `resume TASK_ID` to verify the handoff from Codex.
- **Other assistants** can use the same shared entry point via their own rule file or launch prompt. The adapter is the documented CLI and the JSON it returns.

Before sharing a context with a hosted assistant, review what will leave your machine. `resume` prints your local context and handoff notes to stdout. Follow the host tool's permissions and account terms when deciding which notes it may read. [Codex project rules](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · [Antigravity project rules](https://antigravity.google/docs/rules/)
