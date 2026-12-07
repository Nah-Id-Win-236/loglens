# Changelog

## 0.2.0 — 7 December 2026

- Added a CLI for log analysis, JSON/text output, local server startup, and AI diagnostics.
- Added common JSONL field decoding with physical source-line evidence.
- Added server-generated report downloads in text and JSON formats.
- Added detection of an installed local Qwen coder model and an AI-status refresh control.
- Tested real local inference on synthetic tracebacks using Qwen2.5-Coder 1.5B; cloud features were disabled.
- Included source expressions alongside traceback frames when available.
- Preserved JSON syntax and quoted whitespace when redacting secrets, and made repeated redaction stable.
- Added BOM-marked UTF-16 file support and a Windows startup script.
- Kept CI inactive and documented no-spend usage.

## 0.1.0

- Initial local browser app with exception grouping, evidence references, TF-IDF case retrieval, SQLite history and verified-fix storage.
- Optional schema-validated Ollama integration and synthetic evaluation tools.
