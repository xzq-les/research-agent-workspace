# Reproduce the terminal demo

The reading-time study is fictional. It generates three invented observations and an analysis note. Independent CLI processes use actor labels; the example does not contact Codex, Antigravity, or an online model.

```console
python tools/build.py
python examples/run_demo.py .local/dist/raws.pyz
python examples/run_demo.py .local/dist/raws.pyz --transcript
```

The JSON includes the ignored workspace path, both version checks, the conflict exit code, provenance input, task counts, and lock count. It should report two verified assets and no active locks. Read the note in that generated workspace to see the simulated external edit retained beside the final count.

The transcript condenses actual CLI results. It substitutes names such as `ANALYST_TASK` for random identifiers, shortens hashes, and uses `…` to omit command arguments. It keeps the actual conflict message and final counts. The transcript does not include private data or machine-specific paths.

## Refresh or check the illustration

```console
python tools/render_demo.py .local/dist/raws.pyz
python tools/render_demo.py .local/dist/raws.pyz --check
```

The renderer captures a fresh transcript and turns it into a text-based SVG using only Python's standard library. GitHub's README uses the same file for both languages. The logo and vector layout were created for this repository and do not use external artwork or embedded fonts.
