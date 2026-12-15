# Roadmap

## Available in 0.1.0

Single-host workspaces, persisted task claims, linked handoffs, context recovery, version-aware publication, recovery receipts, asset fingerprints, manual review records and a scripted synthetic demonstration.

## Verified for v0.1.0

- [Public v0.1.0 release](https://github.com/xzq-les/research-agent-workspace/releases/tag/v0.1.0) with a standalone app, source archive and checksums.
- [Hosted CI](https://github.com/xzq-les/research-agent-workspace/actions/runs/49278119580) succeeded on Windows, Ubuntu and macOS with Python 3.11 and 3.12. The matrix covers unit tests, the build, release scanning and reproduction of the demo graphic.

## Next milestones

- Document filesystem-specific behavior and validate against more local environments. Live Office operation remains unverified.
- Investigate the Windows path-length failure reproduced when running the demo from a deeply nested extraction directory.
- Add safe backup inventory and retention controls before deleting accumulated working copies.
- Collect feedback from small research-team pilots using redacted or synthetic issues. Record adoption only from verifiable activity.

## Longer term

Explore export formats for reproducibility tools, schema migrations and narrower client adapters. Evaluate stronger isolation and authenticated team workflows separately from single-account coordination. Cross-machine file sync, autonomous review, reference-manager integration and experiment execution are outside the first release.
