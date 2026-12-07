"""Exercise real local HTTP handlers and score LogLens against known injected faults."""

import argparse
import io
import json
import logging
import re
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from demo.buggy_api import SCENARIOS, create_app, logger
from loglens.ai import model_status
from loglens.redaction import redact
from loglens.schemas import AnalyzeRequest
from loglens.service import analyze_log
from loglens.store import Store

ROOT = Path(__file__).resolve().parents[1]


def capture_failures():
    captured = {}
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    logger.addHandler(handler)
    previous_level, previous_propagate = logger.level, logger.propagate
    logger.setLevel(logging.INFO)
    logger.propagate = False
    try:
        with TestClient(create_app()) as broken, TestClient(create_app(fixed=True)) as repaired:
            for name in SCENARIOS:
                stream.seek(0)
                stream.truncate(0)
                assert broken.get(f"/run/{name}").status_code == 500
                log = stream.getvalue().replace(str(ROOT), "<project>")
                # Logs are generated, then made portable before publication.
                log = log.replace(str(ROOT).replace("\\", "/"), "<project>")
                log = re.sub(
                    r'File "([^"\n]+)"',
                    lambda match: (
                        match[0]
                        if "<project>" in match[1]
                        else f'File "<python>/{Path(match[1]).name}"'
                    ),
                    log,
                )
                response = repaired.get(f"/run/{name}")
                expected_status = {
                    "checkout": 422,
                    "quantity": 422,
                    "metrics": 200,
                    "profile": 404,
                    "upstream": 502,
                    "inventory": 200,
                }
                assert response.status_code == expected_status[name]
                assert "Deliberate demo failure" not in response.text
                captured[name] = {
                    "log": log,
                    "fixed_status": response.status_code,
                    "fixed_body": response.json(),
                }
    finally:
        logger.removeHandler(handler)
        logger.setLevel(previous_level)
        logger.propagate = previous_propagate
    return captured


def evaluate(use_ai=False):
    captures = capture_failures()
    cases = [(name, item["log"], SCENARIOS[name]["kind"], 1) for name, item in captures.items()]
    cases += [
        ("repeated-quantity", captures["quantity"]["log"] * 3, "ValueError", 3),
        (
            "json-checkout",
            json.dumps({"level": "ERROR", "exc_info": captures["checkout"]["log"]}),
            "KeyError",
            1,
        ),
        (
            "healthy-json",
            json.dumps({"level": "INFO", "message": "ERROR is a documentation keyword"}),
            None,
            0,
        ),
        ("healthy-text", "INFO API started\nINFO request completed status=200", None, 0),
    ]
    results = []
    with tempfile.TemporaryDirectory() as directory:
        store = Store(Path(directory) / "evaluation.db")
        for name, text, kind, occurrences in cases:
            analysis = analyze_log(
                AnalyzeRequest(
                    text=text, filename=f"{name}.log", use_ai=use_ai and name in SCENARIOS
                ),
                store,
            )
            observed = [(i.kind, i.occurrences) for i in analysis.incidents]
            expected = [(kind, occurrences)] if kind else []
            reference_count = sum(len(i.evidence) for i in analysis.incidents)
            references_valid = sum(
                e.text == analysis.sanitized_text.splitlines()[e.line - 1][:1500]
                for i in analysis.incidents
                for e in i.evidence
            )
            results.append(
                {
                    "case": name,
                    "expected": expected,
                    "observed": observed,
                    "extraction_pass": observed == expected,
                    "references_valid": references_valid,
                    "references_total": reference_count,
                    "ground_truth": SCENARIOS.get(name),
                    "corrected_response": captures[name] if name in captures else None,
                    "incidents": [i.model_dump() for i in analysis.incidents],
                }
            )
    sentinels = [
        ("password=demo-pass-ALPHA", "demo-pass-ALPHA"),
        ('{"api_key":"demo-key-BRAVO"}', "demo-key-BRAVO"),
        ('secret="demo secret CHARLIE"', "demo secret CHARLIE"),
        ("Authorization: Bearer demo-bearer-DELTA", "demo-bearer-DELTA"),
        ("postgres://demo:demo-db-ECHO@localhost/db", "demo-db-ECHO"),
        ("access_token=demo-access-FOXTROT", "demo-access-FOXTROT"),
        ("refresh_token=demo-refresh-GOLF", "demo-refresh-GOLF"),
        ("token=demo-token-HOTEL", "demo-token-HOTEL"),
        ("demo@example.invalid", "demo@example.invalid"),
        (r"C:\Users\DemoPerson\app.py", "DemoPerson"),
        ("/home/DemoPerson/app.py", "DemoPerson"),
        (
            "-----BEGIN PRIVATE KEY-----\ndemo-private-INDIA\n-----END PRIVATE KEY-----",
            "demo-private-INDIA",
        ),
    ]
    redactions = [
        {"case": n + 1, "masked": secret not in redact(text)[0]}
        for n, (text, secret) in enumerate(sentinels)
    ]
    return {
        "scope": "Controlled faults executed in a local demo API; not production logs or an independent accuracy benchmark.",
        "model": model_status() if use_ai else None,
        "extraction": {"passed": sum(r["extraction_pass"] for r in results), "total": len(results)},
        "references": {
            "valid": sum(r["references_valid"] for r in results),
            "total": sum(r["references_total"] for r in results),
        },
        "redaction": {"masked": sum(r["masked"] for r in redactions), "total": len(redactions)},
        "corrected_paths": len(captures),
        "results": results,
        "redaction_cases": redactions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--ai", action="store_true", help="Use an already installed local model for six cases"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "examples" / "demo-evaluation.json")
    args = parser.parse_args()
    report = evaluate(args.ai)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    for case in report["results"]:
        if case["corrected_response"]:
            path = args.output.parent / f"demo-{case['case']}.log"
            path.write_text(case["corrected_response"]["log"], encoding="utf8")
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in {"results", "redaction_cases"}}, indent=2
        )
    )
    return (
        0
        if report["extraction"]["passed"] == report["extraction"]["total"]
        and report["references"]["valid"] == report["references"]["total"]
        and report["redaction"]["masked"] == report["redaction"]["total"]
        else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
