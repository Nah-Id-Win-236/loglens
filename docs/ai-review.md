# Local AI review of executed demo faults

Reviewed on 7 December 2026 with Qwen2.5-Coder 1.5B. The complete saved responses and expected faults are in [demo-ai-evaluation.json](../examples/demo-ai-evaluation.json). This is an agent assessment of one local run, not independent human feedback or a held-out accuracy study. The fault descriptions existed before inference. Only redacted incident evidence and retrieved cases went to the model; it did not see the full application or the answer key.

## Rubric

Assess the whole response, including its checks. **Useful:** the hypothesis matches the known fault at the level supported by the traceback, includes an actionable check, and invents no call context. **Partial:** some useful guidance, but an unsupported explanation, invented context or a missed distinction needs correction. **Unusable:** absent, contradictory, unsafe or irrelevant. A valid line number alone does not establish that the cited text supports the explanation.

| Executed fault              | Assessment | Evidence and limitation                                                                                                                                                                                                                                                                                   |
| --------------------------- | ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Missing checkout field      | Useful     | Identified absent `user_id`; suggested boundary validation.                                                                                                                                                                                                                                               |
| Invalid quantity            | Useful     | Identified `unknown` as invalid integer input. One check was redundant; exception handling and regression inputs were relevant.                                                                                                                                                                           |
| Empty metrics window        | Useful     | Correctly focused on the zero denominator and empty input. It did not establish the full upstream reason from the log alone.                                                                                                                                                                              |
| Missing profile             | Partial    | Correctly identified `None`, but suggested inspecting where the object was passed to a function. The object is assigned inside the handler logic, not passed as an argument. The not-None check was relevant.                                                                                             |
| HTML upstream response      | Partial    | The suggestion to check HTTP status was useful. The claim of corrupted/incomplete JSON was not established: this fixture is an HTML error page. The parser cites the innermost decoder frame, so the model lacks the outer application context. Baseline guidance explicitly mentions non-JSON responses. |
| Concurrent inventory writer | Useful     | Correctly connected locking with writes and transaction lifetime. The traceback supports a lock, but cannot prove the exact ownership or concurrency arrangement; that is confirmed by the demo source.                                                                                                   |

Summary: **4 useful, 2 partial, 0 unusable**, with **6/6 schema-valid responses citing permitted lines** in this saved run. These six familiar error types are a narrow developer-authored sample. Valid contracts are not equivalent to correct explanations. Neither the model nor the baseline has demonstrated faster debugging than a developer working unaided.

## Resulting engineering decisions

- Keep deterministic evidence and baseline checks visible alongside AI.
- Keep hypotheses unverified until a person investigates them. Do not execute suggestions.
- Preserve the failed/partial examples in the portfolio rather than selecting only good outputs.
- Prioritise outer-frame context and uncertainty in a future iteration; avoid tuning prompts and then reporting the same six cases as independent validation.
- Seek developer feedback using the separate blind [feedback protocol](feedback.md). No participant results have been collected yet.
