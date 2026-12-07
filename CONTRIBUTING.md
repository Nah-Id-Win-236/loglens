# Contributing

Small, reproducible improvements to local Python log investigation are welcome. Please explain the problem and expected behaviour before proposing a substantial new feature.

1. Install the development dependencies with `python -m pip install -e ".[dev]"` in a virtual environment.
2. Use synthetic or explicitly authorised, anonymised logs in issues, tests and screenshots. Never include credentials, personal information or proprietary source code.
3. Add a focused regression test when fixing parser, storage, redaction or API behaviour. Preserve original physical log-line references and keep hypotheses distinct from verified resolutions.
4. Run `python -m pytest -q`, `python -m ruff check .`, `python -m ruff format --check .`, and `python scripts/evaluate.py` before opening a pull request. Use `python -m scripts.evaluate_demo` to exercise the demo integration. Live-model checks are optional and use a separately installed local model.
5. Describe what changed, why, how it was checked, and any limitations. Do not include copied code or other materials without the necessary permission and notices. Contributions are intended for inclusion under the project's MIT licence; identify any separately licensed material clearly.

This is a local single-user tool. Changes should preserve loopback binding, input boundaries and the absence of a paid/cloud AI dependency. No cloud CI or hosting is required to contribute. Maintainer response times are not guaranteed.
