# Development log

## Context

This repository generalizes a locally tested collaboration protocol. The source audit covered control documents, version manifests, task transitions and the scripts' path and locking logic. Historic results establish that the original approach worked in its original environment. This repository has its own tests and version history.

## Work queue

- [x] Read-only source audit and capability map.
- [x] Compare existing task, data and agent tools. Select a local, tool-neutral scope.
- [x] Define privacy isolation and independent synthetic test roots.
- [x] Implement task, publication, recovery and research asset workflows.
- [x] Validate CLI, packaging, restart and concurrent operation in the local Windows environment.
- [x] Review publication files, dependencies and documentation.
- [x] Prepare local release materials and assess the application.
- [ ] Owner approval, first public release and hosted CI verification.

## Continuation

Keep all work in this repository. Public documentation uses synthetic material. Non-release audit notes, test evidence and distribution artifacts live under `.local/`. Source workspaces are read-only, and private research inputs are outside the development scope.

## Verification on 2026-12-14

Windows, Python 3.12.14 and SQLite 3.53.1. The suite ran 17 tests: 16 passed, one was skipped because the local environment denied creating a hard-link fixture. The path validation checks still ran. The first packaging smoke test found that the generated launcher swallowed nonzero exit codes. The explicit packaged entry point now propagates the exit code, with a regression test.

The reviewed bundle ran in a fresh Python environment created with `venv --without-pip`, outside the source tree's import path. The demonstration reported a mean of eight minutes from three fictional records, a matched cross-task version chain, two verified assets and zero active locks. Contention used independent subprocesses. The interrupted-publication test injects failure after the file write, and the Office test uses a simulated owner marker and an OS handle.

The Git index and bundle are checked by `tools/release_check.py`. The privacy scan supplements manual review of all release files. [Dependency and license review](dependencies.md)

The first public release, hosted CI runs on Windows/Linux/macOS, a live Office session, and native Linux/macOS validation are pending. No live AI service or private study data is required to run the synthetic demonstration.
