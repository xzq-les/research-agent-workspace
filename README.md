# Research Agent Workspace

[简体中文](README_zh-CN.md) · [Guide](docs/guide.md) · [Architecture](docs/architecture.md)

Share research work between assistants on one local filesystem. Each assistant claims named files, edits a task-specific working copy, publishes against the version it started from, and leaves a handoff the next assistant can read from disk. A literature note, a derived dataset and a manuscript chapter use the same mechanism.

The command-line application needs Python 3.11+ with SQLite. It runs without package installation, API credentials or a background process. It works with assistants that can run shell commands. Its storage and test examples are independent of any model provider.

## Try the fictional study

From the repository root, build the single-file application and run the generated-data demonstration:

```console
python tools/build.py
python examples/run_demo.py .local/dist/raws.pyz
```

The demo generates three fictional reading times, publishes a note, resumes the handoff under a second label, checks the file's version chain, records a peer review, verifies two assets and reports any remaining locks. It leaves the demo workspace under the ignored `.local/` directory.

## Start a local workspace

```console
python .local/dist/raws.pyz --root .local/my-study init
python .local/dist/raws.pyz --root .local/my-study resume
python .local/dist/raws.pyz instructions
```

Copy the built `raws.pyz` to a location of your choice to use it independently of this source tree. Open the local project in your agent tool. Use the output of `instructions` in that project's agent rule file and replace `raws` with your actual launcher. Keep shared context in `.raws/context.md`. See the [workflow and recovery guide](docs/guide.md) for the complete command sequence.

## Included in 0.1.0

- Persistent task ownership, predecessor links, one-command context recovery and handoff notes.
- Atomic multi-file claims, working copies, SHA-256 conflict checks, a pre-write copy for existing files and recovery records.
- Research asset inventory with optional input fingerprints, availability labels and drift checks.
- Peer review records tied to published bytes. The reviewer supplies the assessment.
- Reproducible single-file packaging and a synthetic integration suite.

Use one trusted, local filesystem. Locking covers participating processes, Windows checks exclusive file access, and POSIX file locks are advisory. Each file is published separately. Read [security boundaries](SECURITY.md) before using sensitive projects. First-release verification is recorded in [development log](docs/development-log.md). See the [roadmap](ROADMAP.md) for future features.
