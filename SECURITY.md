# Security

Use a dedicated local workspace under an account you trust. Task names and reviews are self-declared labels. Hashes identify content. A user who can edit the filesystem can change the database, bypass a cooperative claim or alter a backup. Keep access controls at the OS level.

Portable path checks reject traversal, reserved names, raw write targets, alternate streams, symlinks, junctions and known hard links. They do not sandbox code running as the user or defend against an intentional concurrent directory replacement. Windows protects existing-file writes with an exclusive OS handle. POSIX locks are advisory, and applications that ignore them can race an existing-file write. The journal requires explicit review after an interrupted publication. Avoid files on a network mount or in a directory managed by automatic sync.

The tool itself makes no network requests. Local state can contain research text, filenames, fingerprints and file backups. Exclude `.raws/` and private research folders from commits and sync. Send only approved context to hosted assistants. Deleting a task from an external system does not remove its local copies.

For a suspected vulnerability, use the maintainer's private vulnerability reporting channel once it is enabled on the repository. If it is unavailable, request a private contact without posting exploit details or confidential files in a public issue. Provide version, operating system, and a minimized example using synthetic files. The initial release line is 0.1.x.
