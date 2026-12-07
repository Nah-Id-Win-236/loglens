# LogLens portfolio brief

LogLens helps a developer turn a noisy Python log into a smaller set of errors, inspect the original evidence and reuse fixes that have worked before. It runs locally and combines Python/FastAPI, SQLite, a JavaScript interface, TF-IDF retrieval and an optional local coding model.

## Demonstration and evidence

- [Two-minute guided demo](demo.html), [live demo instructions](demo.md).
- [Architecture diagram](images/architecture.svg).
- [Executed API fault evaluation](../examples/demo-evaluation.json): 10/10 extraction cases, including two negative controls; 24/24 evidence checks; 12/12 synthetic secret sentinels masked.
- Six failing handlers each have a tested corrected path. The logs come from actual executions of a deliberately faulty local API, not a production system.
- [Local AI review](ai-review.md): 4 useful and 2 partial responses in one six-case run. All six passed schema/permitted-line validation, which does not establish semantic correctness.
- 48 automated tests pass. The earlier 18-case synthetic smoke benchmark remains separate; do not combine overlapping suites into an accuracy percentage.
- [Developer feedback kit](feedback.md) is ready. No external participant feedback or real-world productivity results are claimed.

![Executed API traceback in the investigation view](images/api-investigation.jpg)

![Searchable verified demo fix](images/fix-library.jpg)

## Decisions to discuss in an interview

**Why a deterministic baseline?** Error grouping, source references and common checks remain available when the model is absent or its request fails. This also makes part of the behaviour reproducible.

**Why TF-IDF?** It is a transparent, inexpensive retrieval baseline for a small incident library. Lexical similarity can miss paraphrases; it is not confidence that a fix applies. A useful next experiment is a held-out comparison with local embeddings.

**Why local inference?** It avoids a paid API requirement and cloud transmission of logs. Local plaintext storage still requires care. Redaction is best effort; the tested sentinel formats do not prove complete detection.

**What did evaluation reveal?** The model can cite valid evidence while inventing call context or giving a weak explanation. Innermost-frame extraction can omit the application's outer context. The UI therefore separates observed evidence, suggested explanations and recorded resolutions.

**What is the scope?** A local single-user developer tool. There is no authentication or multi-user hosting setup. Public source code does not mean the local server should be exposed to the internet.

Built with Codex assistance. Use the source, failure harness and saved limitations to understand and explain the work; do not claim unaided authorship or production adoption.
