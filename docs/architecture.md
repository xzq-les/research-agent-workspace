# Architecture

## Scope

One local project, one SQLite state file, several independently invoked assistants. The workspace has no model integration or network component. It stores a curated text context and task handoffs, so a new session can reconstruct project state with its existing tool. Existing research files stay in the user-selected workspace.

## Storage and workflow

| Record | Purpose |
| --- | --- |
| `.raws/context.md` | User-maintained research goals, evidence boundaries and open questions |
| `.raws/state.sqlite3` | Versioned schema for tasks, claims, publications, reviews and asset versions |
| `.raws/tasks/<id>/stage/` | Editable working copies of claimed paths |
| `.raws/tasks/<id>/publications/<id>/` | Candidate bytes and, for an existing file, the verified preimage |
| `raw/` | User-managed source data. The publisher refuses writes below this directory |

`begin` reserves all target names in one SQLite transaction. Names use portable case-folded keys, which avoids case aliases across assistants. The claim includes a SHA-256 and byte count for each existing file. A per-task OS-guarded operation file serializes publication, recovery and closure. Task reservations persist after the CLI exits.

`publish` validates the path and candidate, checks the current target while holding an existing-file handle, and commits a `prepared` record before enforcing the write. Windows opens existing files without sharing. POSIX uses advisory `flock` and checks the path identity against the opened inode. Windows first publication uses rename without replacement, and POSIX uses a same-filesystem hard-link installation with no replacement. Existing files are written through the guarded handle, which saves an independent preimage and can preserve file identity and filesystem metadata. Multiple declared paths publish individually.

`finish` requires all declared files to have been published for a `done` outcome. `blocked` and `aborted` record partial work without silently clearing a pending publication. `recover` records a decision only after the current file matches the selected before or after fingerprint. Review attestations identify the specific published bytes. Asset versions identify output and input bytes plus a recorded reproduction method. A later `asset verify` checks for drift.

## Design trade-offs

The transaction covers the task database, and the journal bridges filesystem operations. A machine failure mid-write can leave an existing file incomplete. The prepared record and preimage support recovery, and the operation does not silently retry an overwrite. The runtime assumes a trusted local account and filesystem, keeps copies for recovery, and leaves retention to the project owner. Network mounts, sync directories and shared untrusted accounts are outside the tested design.

See [related tools](landscape.md), [recovery steps](guide.md#interrupted-publication) and [security expectations](../SECURITY.md).
