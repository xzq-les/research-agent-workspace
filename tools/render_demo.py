"""Render the actual synthetic CLI transcript as a standalone, deterministic SVG."""

import argparse
from html import escape
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
GRAPHIC = ROOT / "docs/media/terminal-demo.svg"


def render(transcript: str) -> str:
    lines = transcript.splitlines()
    if not lines or any(len(line) > 85 for line in lines):
        raise ValueError("Terminal lines must fit the fixed-width display")
    width = 920
    height = 114 + len(lines) * 25
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        '  <title>Research Agent Workspace terminal demo</title>',
        '  <desc>Actual condensed CLI output for the fictional reading-time study. An external edit blocks publication. The next task recovers the workflow and verifies two assets and zero active locks.</desc>',
        f'  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="22" fill="#101C32"/>',
        '  <rect x="26" y="27" width="7" height="24" rx="3" fill="#8DE5ED"/>',
        '  <text x="48" y="41" fill="#EDF3FF" font-family="Segoe UI, Helvetica, sans-serif" font-size="20" font-weight="700">Research Agent Workspace</text>',
        '  <text x="48" y="65" fill="#A9B9D4" font-family="Segoe UI, Helvetica, sans-serif" font-size="14">Recorded CLI run · fictional reading-time study</text>',
        '  <path d="M28 81H892" stroke="#394A69" stroke-width="1"/>',
        '  <g font-family="Cascadia Mono, Consolas, Menlo, monospace" font-size="16">',
    ]
    for index, line in enumerate(lines):
        if line.startswith("$"):
            x, color = 31, "#8DE5ED"
        else:
            x, color = 54, "#FFCB93" if line.startswith("Conflict:") else "#DCE6FF"
        parts.append(f'    <text x="{x}" y="{109 + index * 25}" fill="{color}">{escape(line)}</text>')
    return "\n".join([*parts, "  </g>", "</svg>", ""])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path)
    parser.add_argument("--check", action="store_true", help="fail if the checked-in SVG differs")
    args = parser.parse_args()
    command = [sys.executable, "-I", "-B", str(ROOT / "examples/run_demo.py"), str(args.app.resolve()), "--transcript"]
    observed = subprocess.run(command, check=True, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
    picture = render(observed.stdout)
    if args.check:
        if GRAPHIC.read_text(encoding="utf-8") != picture:
            print("Terminal SVG differs from a fresh demo run", file=sys.stderr)
            return 1
        print("Terminal SVG matches a fresh synthetic CLI run.")
    else:
        GRAPHIC.write_text(picture, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
