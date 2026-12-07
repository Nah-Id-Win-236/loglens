# Evaluation methodology

## What is measured

`scripts/evaluate.py` uses 18 hand-curated synthetic examples in `examples/evaluation.json`:

- 15 positive examples covering supported exception and log-level shapes.
- Three negative examples that should produce no incident.
- Seven queries with expected top-ranked cases from the synthetic demo library.
- A check that every emitted evidence reference points to the original source text.

The benchmark creates an isolated temporary database. It does not depend on a developer's saved history, network access or an AI model. Extraction succeeds when the example produces exactly the expected incident kind, or no incidents for a negative example. Retrieval succeeds when the expected case ranks first.

The unit/API tests separately exercise multi-line traces, duplicate grouping, frame separation, negative inputs, secret handling, resolution persistence, local request boundaries, and mocked model output validation.

## What is not established

These fixtures are small, human-selected and close to the supported patterns. They are regression checks, not a statistically representative sample. The seven retrieval targets are known demo incidents. The benchmark is not held out from development and cannot justify a broad accuracy claim.

Valid line references establish referential integrity, not factual support for a hypothesis. No benchmark metric here measures causal diagnosis, time saved, correctness of a suggested fix, or live-LLM quality. Mocked model tests check the adapter contract, not a model's reasoning.

## Extending the evaluation

1. Collect consented and anonymised logs with known resolutions. Keep all variants of one underlying incident in the same split.
2. Label incident boundaries, relevant case matches, and evidence supporting each diagnosis.
3. Freeze a test split before adjusting extraction rules, retrieval thresholds or prompts.
4. Compare keyword search, TF-IDF and embedding retrieval using recall@k and mean reciprocal rank.
5. Have a reviewer score hypotheses for correctness, support, actionable next checks and unsupported claims.
6. Record latency and local-model hardware. Test both model availability and failure cases.
7. Measure usefulness with a small debugging task study, including a baseline workflow and the time required to verify the tool's suggestions.
