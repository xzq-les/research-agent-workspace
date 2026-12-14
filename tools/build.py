"""Build a reproducible, dependency-free zip application from approved source files."""

import argparse
from pathlib import Path
import zipfile


SOURCE = Path(__file__).resolve().parents[1] / "src"
MODULES = (
    "__main__.py",
    "research_agent_workspace/__init__.py",
    "research_agent_workspace/__main__.py",
    "research_agent_workspace/assets.py",
    "research_agent_workspace/cli.py",
    "research_agent_workspace/files.py",
    "research_agent_workspace/workspace.py",
)


def build(output: Path) -> None:
    license_file = SOURCE.parent / "LICENSE"
    entries = [(name, SOURCE / name) for name in MODULES] + [("LICENSE", license_file)]
    for name, path in entries:
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(SOURCE.parent):
            raise ValueError(f"Unapproved source entry: {name}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, path in sorted(entries):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, path.read_bytes().replace(b"\r\n", b"\n"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=Path(".local/dist/raws.pyz"))
    build(parser.parse_args().output)
