"""Opt-in live local-model contract check. Never downloads a model or uses cloud AI."""

import json
import time

from loglens.ai import enrich, model_status
from loglens.parser import extract_incidents


def main():
    status = model_status()
    if not status["available"]:
        print(json.dumps(status, indent=2))
        return 2
    examples = [
        'Traceback (most recent call last):\n  File "checkout.py", line 42, in create_order\n    return payload["user_id"]\nKeyError: user_id',
        'Traceback (most recent call last):\n  File "ingest.py", line 12, in quantity\n    return int("unknown")\nValueError: invalid literal for int() with base 10: unknown',
        'Traceback (most recent call last):\n  File "stats.py", line 8, in average\n    return total / count\nZeroDivisionError: division by zero',
    ]
    results = []
    for example in examples:
        incidents = extract_incidents(example)
        start = time.perf_counter()
        message = enrich(incidents)
        results.append(
            {
                "kind": incidents[0].kind,
                "status": message,
                "seconds": round(time.perf_counter() - start, 2),
                "evidence_lines": [e.line for e in incidents[0].evidence],
                "response": incidents[0].ai.model_dump() if incidents[0].ai else None,
            }
        )
    report = {
        "model": status["model"],
        "scope": "Three synthetic cases; validates response schema and source references, not general root-cause accuracy.",
        "accepted": sum(r["response"] is not None for r in results),
        "total": len(results),
        "results": results,
    }
    print(json.dumps(report, indent=2))
    return 0 if report["accepted"] == report["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
