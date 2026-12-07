# Release verification — 0.2.0

Checked on Windows with Python 3.13 on 7 December 2026.

## Automated checks

Portfolio follow-up: 48 tests now pass, including the executable demo harness. Its 10 extraction cases, 24 evidence checks and 12 redaction sentinels pass; all six corrected API paths execute. Six local-model responses were saved and reviewed: four useful and two partial. See [the portfolio brief](portfolio.md) for the demo, screenshots and limitations. External participant feedback is pending.

- 46 unit/API tests passed.
- Ruff lint and Python syntax/format checks passed.
- The browser JavaScript passed Node's syntax check.
- The synthetic benchmark matched 18/18 expected extraction outcomes, 7/7 expected top-ranked cases, and 15/15 source-reference checks.
- The CLI processed a structured JSONL example and exported redacted JSON.
- A distributable Python wheel was built successfully.

## Live local AI

The official portable Ollama 0.40.21 archive was verified against its published SHA-256 checksum. Qwen2.5-Coder 1.5B was downloaded and used locally, with Ollama cloud features disabled.

Three synthetic tracebacks produced schema-valid hypotheses with references restricted to supplied evidence lines. After the final prompt update, measured request times were approximately 4.44 s, 3.96 s, and 3.23 s for KeyError, ValueError, and ZeroDivisionError respectively on this computer. These are individual smoke checks, not representative performance or diagnosis-accuracy estimates.

An earlier response included an incorrect extra arithmetic check. The prompt was improved and the examples were rerun. That observation reinforces the UI's distinction between unverified AI suggestions and developer-recorded resolutions. Schema and citation checks do not guarantee semantic correctness.

## Browser verification

The local interface detected the installed model, analysed the JSON worker sample with AI enabled, redacted its synthetic secret, displayed a hypothesis citing source line 2, and downloaded a text report successfully.

## Cost boundary

No paid model API or cloud hosting was used. Model files and inference stay on the local computer. The repository has no active GitHub Actions workflow. The example CI configuration is documentation only.

## Scope

This is a completed local, single-user release. It is not a hosted multi-user service or a claim of comprehensive secret detection or automated root-cause diagnosis. See the README for supported formats, limits and setup instructions.
