# Contributing

Start by describing the workflow, affected OS and expected result. Use fictional research material in fixtures and screenshots. For a bug, demonstrate the behavior with the fewest independent CLI calls that reproduce it. Keep compatible changes to task and publication state in the Python standard library.

```console
python -B -m unittest discover -s tests -v
python tools/build.py
python examples/run_demo.py .local/dist/raws.pyz
```

Include the test names and platforms actually run. Explain any change to state recovery, locking or portability in the architecture docs. Use the security reporting route for vulnerabilities. Only contribute material you may redistribute under the repository's license.
