# Related projects and fit

| Project | Strength | Fit for this workspace |
| --- | --- | --- |
| [Beads](https://github.com/gastownhall/beads) | Dependency-aware, persistent issue and agent memory, with Dolt synchronization | Use it for larger task graphs or distributed issue workflows. Research Agent Workspace focuses on per-file local publication and research input provenance. |
| [DVC](https://github.com/treeverse/dvc) | Dataset and model versioning, experiment tracking and reproducible pipeline execution | Use it when you need cached artifacts or automated pipeline re-execution. Research Agent Workspace records file-level handoffs and how to check their inputs. |
| [OpenHands](https://github.com/OpenHands/OpenHands) | Agent execution, sandboxing and workspace orchestration | Use it to run and isolate agents. Research Agent Workspace coordinates existing agents through a shared folder and CLI. |
| [AGENTS.md](https://github.com/agentsmd/agents.md) | A common text format for agent instructions | Use it as the entry point. The workspace adds machine-readable task ownership, version checks, and recovery. |

The target users are graduate researchers, small labs and independent reviewers who alternate assistants and need to trace where an artifact came from. A useful pilot is a research note with a small, local data table, a revision by a second assistant, and a review of the result. For larger projects keep reference management or pipelines in the tools already responsible for them, and use this workspace to coordinate local authors and reviewers.

Maintenance can start with reproducible bug reports using the fictional fixture, focused tests for operating-system behavior, a visible compatibility matrix, and changelog entries tied to actual releases. Adoption and feedback should be reported only when measurable.
