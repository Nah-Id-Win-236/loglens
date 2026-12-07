# Two-minute LogLens demonstration

Open [the guided screenshot tour](demo.html) in a browser. It runs locally, lasts two minutes, and supports pause and next/previous controls. It uses actual captured app screens; it is a narrated-by-captions tour, not a screen recording or a hosted service.

For a live demonstration, start LogLens and follow this sequence:

| Time      | Action                                            | What to explain                                                                                                                      |
| --------- | ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| 0:00-0:20 | Paste `examples/demo-checkout.log` and analyse it | The traceback came from an executed FastAPI handler, with deliberately missing input.                                                |
| 0:20-0:40 | Show the KeyError and source lines                | Grouping and source evidence work without a model.                                                                                   |
| 0:40-1:00 | Enable local AI and analyse again                 | The local model suggests a hypothesis; the UI labels it unverified.                                                                  |
| 1:00-1:20 | Show the corrected demo path, then save its fix   | Missing `user_id` now returns HTTP 422 rather than a server failure. A suggested fix becomes a recorded fix only after verification. |
| 1:20-1:40 | Search the incident library for `user_id`         | SQLite stores the resolution; TF-IDF retrieves related incidents. Similarity is not correctness probability.                         |
| 1:40-2:00 | Export a report and show evaluation results       | 48 tests, 10 controlled extraction cases, 24 evidence checks and 12 secret sentinels. No claim of production diagnosis accuracy.     |

## Reproduce the failures

From the repository root, after installing `.[dev]`:

```powershell
python -m scripts.evaluate_demo
python -m scripts.evaluate_demo --ai --output examples/demo-ai-evaluation.json
```

The first command executes six failing HTTP handlers in process, checks their corrected versions, generates portable logs, then scores LogLens. The second additionally requests the already installed local model for the six distinct faults; it never downloads one. Results overwrite the named generated artifacts.

To inspect the deliberately faulty API interactively, run this in a separate terminal:

```powershell
python -m uvicorn demo.buggy_api:app --host 127.0.0.1 --port 8001
```

Visit `/docs` on that port. `GET /run/checkout`, `/run/quantity`, `/run/metrics`, `/run/profile`, `/run/upstream` and `/run/inventory` deliberately fail. No remote dependency is called. The upstream HTML response is a local fixture. SQLite contention uses a disposable temporary database. Corrected handlers are instantiated by `create_app(fixed=True)` in the evaluation.

This repository includes the source demo; the installed LogLens wheel contains only the main application.
