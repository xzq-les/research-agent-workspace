# Research Agent Workspace development

Work from the repository root. Read `docs/development-log.md`, `docs/architecture.md` and `ROADMAP.md` before modifying behavior. Record changes, platform checks and unresolved evidence in the development log before handoff.

Keep the runtime on the Python standard library. Use synthetic fixtures or material with documented redistribution rights. Do not import private workspaces, conversations, credentials, machine paths or project files into this repository. Live workspace state, tests, archives and packaging scratch space belong under ignored local directories.

Run `python -B -m unittest discover -s tests -v` and packaging smoke checks after behavior changes. Fail closed on unresolved publications and path violations. Describe actual guarantees and OS-specific test coverage in public docs. Ask the owner before creating a remote, publishing a release or submitting an application.
