# LogLens

**Find the signal in your stack trace.**

A local developer tool that turns Python tracebacks and application logs into grouped incidents, line-level evidence, and debugging leads. Save a verified fix once, then retrieve it when a similar error appears again.

LogLens combines a deterministic analysis baseline, TF-IDF incident retrieval, and an **optional local LLM through Ollama**. The interface clearly distinguishes observations, pattern-based hypotheses, model-generated hypotheses, synthetic examples, and user-recorded fixes.

## What you can do

- Paste a log, upload a text file, or try three synthetic application samples.
- Extract Python exceptions and explicit error/warning messages; group repeated signatures at the same failing frame.
- Follow evidence back to the original line numbers in the saved, redacted log.
- Search similar resolved incidents using word/bigram TF-IDF and cosine similarity.
- Save or update a verified resolution in SQLite; it becomes searchable immediately.
- Reopen investigations from history and export a plain-text report.
- Optionally add structured, evidence-cited hypotheses from a locally running Ollama model.
- Inspect the API at `/docs` and reproduce the benchmark and tests.

## Cost

The app runs on your computer with no paid API, hosting, subscription, or cloud CI requirement. Optional AI uses a local Ollama model; model downloads are not automatic. GitHub Actions is not enabled, so pushing this private repository will not start hosted runners.

## Run locally

Python 3.11 or newer is required. The standard workflow needs no API key or AI model.

### Windows PowerShell

From the repository folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn loglens.app:app --host 127.0.0.1 --port 8000
```

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m uvicorn loglens.app:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. Select **Checkout API**, click **Analyse log**, open an incident, and save a fix you verified. Search for that fix in **Incident library** or reopen the run from **History**.

### Optional: local AI

Install [Ollama](https://ollama.com/) separately and download a model suitable for your computer. LogLens does not download models automatically. Use the exact model name shown by `ollama list`:

```powershell
$env:LOGLENS_OLLAMA_MODEL = "YOUR_INSTALLED_MODEL_NAME"
.\.venv\Scripts\python.exe -m uvicorn loglens.app:app --host 127.0.0.1 --port 8000
```

On macOS/Linux, prefix the launch command with `LOGLENS_OLLAMA_MODEL=YOUR_INSTALLED_MODEL_NAME` instead.

Enable **Add local AI hypotheses** in the app. Only redacted incident messages and evidence are sent to `127.0.0.1:11434/api/chat`. Model responses must satisfy a JSON schema and cite only supplied evidence line numbers. Failed requests, invalid output, and invented line references fall back to the normal analysis. At most five incident groups are sent per run, with a 35-second timeout per request. The integration follows the [Ollama structured-output API](https://docs.ollama.com/api).

The model can still produce an incorrect explanation even when its citations are valid. Hypotheses remain unverified until a developer investigates them. No commands or proposed fixes are executed.

## Generate your own reproducible failures

```powershell
.\.venv\Scripts\python.exe scripts/generate_failures.py > examples/generated-local.log
```

The generator deliberately triggers five Python failures in memory: a missing field, invalid numeric input, zero division, an absent module, and an unexpected `None`. It does not modify external services or application data. Upload the generated log to investigate it. Generated logs may include local paths, so review them before sharing.

## Verification

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe scripts/evaluate.py
```

The test suite covers grouping, separate failing frames, evidence references, redaction before storage, resolution updates and retrieval, input limits, history, origin/host boundaries, and mocked local-model success and failure paths.

The evaluation uses **14 curated synthetic examples**, including two negative examples, and six demo-library retrieval queries. It reports exception-extraction matches, retrieval top-1 hits, and evidence-reference validity. This is a smoke benchmark, **not an estimate of real-world root-cause accuracy**. It does not evaluate a live LLM. See [evaluation methodology](docs/evaluation.md) for limitations and how to extend it.

All checks run locally at no service cost. An inactive GitHub Actions example is included in `docs/ci-template.yml` for future use; no automatic or manual cloud workflow is enabled in this repository.

## Architecture

```mermaid
flowchart LR
    A[Paste or upload] --> B[Size checks and redaction]
    B --> C[Exception extraction and grouping]
    C --> D[Pattern guidance]
    C --> E[TF-IDF case retrieval]
    C --> F[Optional local Ollama]
    D --> G[Evidence-first investigation]
    E --> G
    F --> G
    G --> H[SQLite history]
    G --> I[Developer verifies and records a fix]
    I --> E
```

| Component | Responsibility |
| --- | --- |
| `loglens/parser.py` | Extract exception/level signatures, failing frames and source evidence; group repeats |
| `loglens/redaction.py` | Remove common credentials, email addresses and home-directory names |
| `loglens/store.py` | Store redacted investigations and fixes; rank matching cases |
| `loglens/ai.py` | Request and validate optional local-model hypotheses |
| `loglens/app.py` | FastAPI endpoints, input boundaries and static app |
| `loglens/static/` | Responsive UI in HTML, CSS and plain JavaScript |

Read [the project walkthrough](docs/walkthrough.md) for the design decisions and a suggested learning path through the code.

## API example

```bash
curl http://127.0.0.1:8000/api/analyses \
  -H "Content-Type: application/json" \
  -d '{"text":"KeyError: missing_user_id", "filename":"example.log", "use_ai":false}'
```

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Backend status and local-AI configuration |
| `GET` | `/api/samples` | Synthetic sample logs |
| `POST` | `/api/analyses` | Analyse a log |
| `GET` | `/api/analyses` | Recent investigation summaries |
| `GET` | `/api/analyses/{id}` | Reopen an investigation |
| `POST` | `/api/analyses/{id}/incidents/{incident_id}/resolution` | Record or update a fix |
| `GET` | `/api/cases?q=...` | List or search resolved cases |

## Scope and limitations

- **Local, single-user application.** Bind to loopback. This release has no authentication, multi-user isolation, quotas or hosted deployment setup.
- Supports Python exceptions and explicit `ERROR`, `CRITICAL`, `FATAL`, `WARNING` and `WARN` messages. It is not a complete parser for every logging format or language. JSON logs are treated as text, not structurally decoded.
- Grouping normalises numeric message values. Distinct failures at the same frame with otherwise similar messages may merge. Distinct failing frames remain separate.
- TF-IDF similarity is lexical relevance, not a probability that the prior fix applies. Cases with little shared vocabulary may be missed.
- Redaction is best-effort pattern matching, not comprehensive secret or personal-data detection. Inspect logs before using them. Input is redacted before persistence and optional model requests; no cloud-model fallback exists.
- Local history is stored as plaintext in `.local/loglens.db` by default. Set `LOGLENS_DB` to change the database location. Stop the app and remove the database to reset local history and user fixes; synthetic demo cases are recreated at startup.
- Input is limited to 200,000 characters, 100 distinct incident groups and a 1.5 MB request body. The browser accepts files up to 800 KB and applies the character limit too.

## Next useful improvements

1. Test against consented, anonymised logs from real development projects.
2. Add structured JSON-log parsing and timestamp/request-ID correlation.
3. Compare TF-IDF retrieval with a small local sentence-embedding model on a held-out incident set.
4. Evaluate live-model hypotheses with human-labelled evidence and correctness criteria.
5. Add browser end-to-end tests for upload, resolution saving, search and history.

Built with AI assistance from Codex. The walkthrough and benchmark make the implementation and its limitations inspectable. MIT licensed.
