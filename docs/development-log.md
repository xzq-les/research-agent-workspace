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
- [x] Prepare bilingual first-release landing pages, an original logo and a terminal SVG from a verified synthetic run.
- [x] Verify the newcomer walkthrough, assess all local Git history and prepare the formal distribution files.
- [x] Owner approval, first public release and hosted CI verification.

## Continuation

Keep all work in this repository. Public documentation uses synthetic material. Non-release audit notes, test evidence and distribution artifacts live under `.local/`. Source workspaces are read-only, and private research inputs are outside the development scope.

## Verification on 2026-12-14

Windows, Python 3.12.14 and SQLite 3.53.1. The suite ran 17 tests: 16 passed, one was skipped because the local environment denied creating a hard-link fixture. The path validation checks still ran. The first packaging smoke test found that the generated launcher swallowed nonzero exit codes. The explicit packaged entry point now propagates the exit code, with a regression test.

The reviewed bundle ran in a fresh Python environment created with `venv --without-pip`, outside the source tree's import path. The demonstration reported a mean of eight minutes from three fictional records, a matched cross-task version chain, two verified assets and zero active locks. Contention used independent subprocesses. The interrupted-publication test injects failure after the file write, and the Office test uses a simulated owner marker and an OS handle.

The Git index and bundle are checked by `tools/release_check.py`. The privacy scan supplements manual review of all release files. [Dependency and license review](dependencies.md)

At this checkpoint the public release and hosted CI were pending. See [public release verification](#public-release-verification) for the subsequent hosted results. No live AI service or private study data is required to run the synthetic demonstration.

## Formal release verification

The Windows/Python 3.12 automated suite now includes SVG safety and commit identity checks. Of 19 tests, 18 passed and one hard-link fixture was skipped because the environment could not create a hard link. A fresh environment without installed packages ran the standalone application and the documented manual handoff. That workflow completed both tasks and cleared their locks.

The executable demo ran against the release bundle. It blocked the stale publish with exit code 1, preserved the simulated external edit, retried from the new baseline and verified two asset versions. Final status was two completed tasks, one intentionally blocked task and zero active locks. A fresh run reproduced the checked-in SVG. The graphics were also reviewed in a local browser preview. The Mermaid source is checked into both READMEs for GitHub rendering.

The release gate checks tracked sources, the allowlisted SVG files, all local commit identities and accessible history, and the exact contents of the application and source archives. Current application behavior is limited to the local workspace contract.

## Public release verification

[v0.1.0](https://github.com/xzq-les/research-agent-workspace/releases/tag/v0.1.0) was published on 2026-12-15. All six jobs in the [hosted matrix](https://github.com/xzq-les/research-agent-workspace/actions/runs/49278119580) succeeded on Windows, Ubuntu and macOS with Python 3.11 and 3.12. Each job runs the unit-test suite, builds the app, scans the release files and reproduces the demo graphic. The public downloads were rechecked against their published hashes and the standalone app was exercised in an isolated environment. The hosted matrix does not establish compatibility with every local filesystem. Live Office operation remains unverified.
