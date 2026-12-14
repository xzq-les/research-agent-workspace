# Dependencies and licensing

The application source, documentation and display assets use MIT. The implementation was written for this repository around a previously tested workflow pattern. The example generates fictional observations. The original SVG logo uses geometric paths, and the other SVG renders the real demo transcript as standalone vector text and shapes. The SVGs use system font fallbacks. The release includes no embedded fonts, third-party artwork, private research data, or source code from earlier private projects.

| Dependency | Where it runs | License review and distribution |
| --- | --- | --- |
| [CPython standard library](https://docs.python.org/3/license.html) | Runtime, build, and tests | Python is supplied by the user or CI runner. The application archive bundles no interpreter or standard-library code. |
| [SQLite](https://www.sqlite.org/copyright.html) | Through Python's `sqlite3` module | SQLite is public domain. It comes from the user's Python build and is not bundled. |
| [Git](https://git-scm.com/about/free-and-open-source) | Release scan and local development | Git runs as a separate program. The end-user CLI and offline demo do not require Git. |
| [checkout](https://github.com/actions/checkout/blob/11bd71901bbe5b1630ceea73d27597364c9af683/LICENSE) and [setup-python](https://github.com/actions/setup-python/blob/a26af69be951a213d495a4c3e4e4022e16d87065/LICENSE) | Optional hosted GitHub CI | Both are MIT-licensed and pinned to reviewed release revisions. Action source and dependencies are not bundled. |

There are no PyPI runtime, build or test dependencies. `LICENSE` applies to the material in this repository. Anyone proposing a new bundled dependency or data asset should document its license, redistribution conditions and provenance in the contribution. [OSI MIT license](https://opensource.org/license/mit)
