# Understanding LogLens

This guide is for learning the project well enough to modify it and explain the choices in an interview.

## Follow one request

1. The browser sends `text`, `filename`, and `use_ai` to `POST /api/analyses`.
2. FastAPI validates the request. Whitespace-only and binary-looking logs are rejected.
3. `redact()` removes common secret patterns while keeping source line numbers useful.
4. `extract_incidents()` walks the redacted lines, finds exception signatures, tracks the last Python stack frame and creates grouped incidents.
5. Each incident receives conservative guidance for its exception type. The observation describes what the exception establishes; the hypothesis describes a possibility to investigate.
6. The store turns saved incident documents into TF-IDF vectors and ranks them by cosine similarity to the current error.
7. If requested and configured, the local AI adapter sends limited evidence to Ollama. It validates the response shape and evidence references.
8. The result is saved to SQLite and shown in the UI. Saving a verified resolution adds a searchable user case.

## Why these choices?

**A useful baseline before a model.** Exception extraction and retrieval should work even when a model is unavailable. This also makes it possible to compare future model-based improvements against an explicit baseline.

**TF-IDF instead of embeddings initially.** It is lightweight, transparent, and works without model downloads. Its weakness is vocabulary mismatch. A future embedding system should earn its complexity through measured retrieval improvements.

**SQLite instead of a database service.** It makes the app easy to run and suitable for one developer's local incident library. The resolution operation uses a transaction to keep the investigation and library consistent.

**Plain JavaScript instead of a frontend framework.** The app has three views and a modest amount of state. Direct DOM construction keeps it small and ensures log content is rendered as text rather than injected HTML.

**AI as a hypothesis generator.** An exception alone rarely proves the underlying root cause. The model sees only supplied evidence, cannot run tools, and must cite existing lines. Citation validation prevents invented references; it cannot establish that the explanation is true.

## A practical learning sequence

1. Run the samples and inspect `/docs`.
2. Read the extraction tests, then step through `parser.py` with a short traceback.
3. Add guidance for another Python exception and meaningful positive/negative tests.
4. Follow how `resolve()` saves the fix and how `search()` retrieves it.
5. Add a new synthetic failure to the generator and benchmark.
6. Configure a local model and compare its hypotheses with the baseline on the same incidents.

## Questions you should be able to answer

- What exactly counts as a duplicate incident here?
- Why can two identical exception messages come from different incidents?
- What does a TF-IDF score mean, and what does it not mean?
- Which data reaches the model? Which data reaches SQLite?
- What happens if the model is unavailable or cites a nonexistent line?
- How would you evaluate whether debugging time actually improves?
- What would need to change before a team could safely host this application?

## Demo script

1. Select **Checkout API**, then analyse it.
2. Show that the repeated `KeyError` is grouped and the bearer token is redacted.
3. Explain the observation/hypothesis distinction and source-line references.
4. Save an illustrative fix after verifying it in a sample application.
5. Find that fix in the incident library, then reopen the original investigation from history.
6. Run the tests and benchmark. Explain why synthetic benchmark results do not establish real-world root-cause accuracy.

Do not present generated code as something you understand until you have reviewed and modified it yourself. Being able to discuss a design trade-off and a limitation is more useful than memorising a feature list.
