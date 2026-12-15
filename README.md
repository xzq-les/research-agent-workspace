<img src="docs/media/logo.svg" alt="Research Agent Workspace mark" width="72" height="72">

# Research Agent Workspace

**Hand off local research work between AI assistants without losing context or overwriting an intervening edit.**

**English** · **[简体中文](README_zh-CN.md)** · [Guide](docs/guide.md) · [Roadmap](ROADMAP.md)

`v0.1.0` · [MIT](LICENSE) · Python 3.11+ with SQLite · No API key or third-party Python packages

## Why use it?

When a manuscript note, analysis result, or figure moves between assistants, the next session needs the current files, the decisions behind them, and a way to tell whether someone else has edited them. Research Agent Workspace gives each task a claim, a working copy, and a handoff stored in one shared local folder.

## Five-minute quick start

From the repository root or the extracted source archive:

```console
python tools/build.py
python examples/run_demo.py .local/dist/raws.pyz --transcript
```

This fictional study starts with three reading times. Analyst publishes a note, Verifier reads the handoff, and the CLI blocks a stale publication after a simulated external edit. Verifier starts from the new baseline, preserves the edit, and completes the note. The demo checks the original data and derived note, then reports two completed tasks, one intentionally blocked task, and zero active locks. Generated files stay in the ignored `.local/` directory.

![Recorded CLI output showing a handoff, a rejected stale write, successful retry, two verified assets, and zero active locks](docs/media/terminal-demo.svg)

For a new project, place the standalone `raws.pyz` in your current directory. Use a locally built copy or [download it from the v0.1.0 release](https://github.com/xzq-les/research-agent-workspace/releases/tag/v0.1.0):

```console
python raws.pyz --version
python raws.pyz --root study init
python raws.pyz --root study resume
```

[Walk through your first manual handoff](docs/guide.md#install-and-initialize) · [Reproduce the terminal graphic](docs/demo.md)

Tried the synthetic demo or a local handoff? Share your environment, the workflow you attempted, and what worked or failed in [Issues](https://github.com/xzq-les/research-agent-workspace/issues). Use synthetic or redacted examples only.

## Architecture

```mermaid
flowchart LR
    A["Codex or another assistant"] --> C["raws CLI"]
    B["Antigravity or another assistant"] --> C
    subgraph W["One local research workspace"]
        S["Shared context and task notes"]
        D["SQLite tasks, locks, publications, reviews and assets"]
        T["Task working copies and pre-write backups"]
        F["Research files and protected raw/ inputs"]
    end
    C --> S
    C --> D
    C --> T
    C --> F
```

## Task workflow

```mermaid
flowchart TD
    A["Agent A claims files and edits the working copy"] --> P["Publish after checking the baseline"]
    P --> H["Finish and write handoff"]
    H --> B["Agent B resumes and claims the next task"]
    B --> V{"Target still matches its baseline?"}
    V -->|Yes| D["Publish, finish and verify asset provenance"]
    V -->|No| R["Preserve the external version and close as blocked"]
    R --> N["Start a fresh task from the current file and merge"]
    N --> V
```

| Core feature | What you get |
| --- | --- |
| Tasks and handoffs | Persistent ownership, predecessor links, shared context, task status and lock queries |
| Version-aware publication | Atomic multi-file claims, edits through working copies, SHA-256 checks, pre-write copies and recovery records |
| Research provenance | Output and input fingerprints, availability labels, recorded methods and drift checks |
| Review trail | A reviewer-supplied verdict tied to the published bytes |

## Connect Codex and Antigravity

1. Open the same local study folder in Codex or Antigravity **Local** mode. Use one active root, especially in Antigravity workspaces that can contain several folders.
2. Run `python raws.pyz instructions` from the folder containing the app. Add the generated rules to your study's `AGENTS.md` and replace the sample `raws` launcher with the actual Python invocation. Use an explicit `--root` when your terminal starts elsewhere.
3. Start each task with `resume` and end it with `finish`. Before the first handoff, have the second session confirm its actual working directory and read the predecessor by task ID. [Detailed setup](docs/guide.md#tool-adapters)

## FAQ and limits

- **Does it sync between computers or call a model API?** It coordinates assistants on one trusted local filesystem. Model sessions, accounts, and cross-device sync are handled by other tools.
- **Does it run peer review?** The reviewer supplies the assessment. The CLI records the verdict and verifies which published bytes it applies to.
- **What can the locks protect?** Windows uses exclusive handles for existing files. POSIX locks are advisory, and each file publishes separately. A conflicting or interrupted publication appears in the task history. [Conflict and recovery guide](docs/guide.md#interrupted-publication)
- **What if Windows reports `WinError 206`?** Use a shorter workspace or source extraction path. The v0.1.0 demo can exceed Windows path limits when run from a deeply nested folder.
- **Which platforms were tested?** The [hosted CI run](https://github.com/xzq-les/research-agent-workspace/actions/runs/49278119580) completed successfully on Windows, Ubuntu and macOS with Python 3.11 and 3.12. The matrix runs the unit-test suite, builds the app, checks the release package and verifies the demo graphic. A local Windows hard-link fixture was previously skipped when the environment refused to create it. Successful CI does not establish support for every filesystem or Office client. Live Office testing remains unverified. [Verification details](docs/development-log.md#public-release-verification)

[Architecture details](docs/architecture.md) · [Roadmap](ROADMAP.md) · [Contribute](CONTRIBUTING.md) · [Security](SECURITY.md)
