# Source workflow audit

The source workflow used one local root, explicit task IDs and actor labels, short-lived commands, a shared Markdown entry point, staged edits, SHA-256 checks, file locks, pre-write copies and task-level journals. Its evidence included independent subprocess contention tests and a real cross-tool transfer of a synthetic file. This audit uses those design properties and does not reproduce source material, code, test logs or configuration.

| Area | Audit and implementation choice |
| --- | --- |
| Tasks | Keep explicit ownership, declared paths, separate completion records and a resumable handoff. Use an SQLite transaction for multi-path claims. |
| Publish | Keep staged candidates, content verification under an OS handle, first-writer-wins creation and recovery evidence. Keep preimages for every existing target. |
| Tools | Use one CLI and one human-written Markdown context. Models, conversations, hooks and agent installations remain outside the runtime. |
| Research | Keep facts, derivations and review attestations attributable. Record local fingerprints, asset classification and reproduction steps. |
| Guarantees | Actor labels represent cooperative attribution. Content hashes establish byte identity. The source system's validation does not establish behavior on another filesystem or with all Office clients. |
