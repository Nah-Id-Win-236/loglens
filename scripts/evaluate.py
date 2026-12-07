"""Small transparent regression benchmark, not a production accuracy estimate."""

import json
import tempfile
from pathlib import Path

from loglens.parser import extract_incidents
from loglens.store import Store

root = Path(__file__).resolve().parents[1]
examples = json.loads((root / "examples/evaluation.json").read_text())
extraction_correct = 0
top1 = 0
retrieval_total = 0
evidence_valid = 0
evidence_total = 0
failures = []
with tempfile.TemporaryDirectory() as directory:
    store = Store(Path(directory) / "evaluation.db")
    for case in examples:
        incidents = extract_incidents(case["text"])
        observed = incidents[0].kind if len(incidents) == 1 else None
        correct = observed == case["kind"] and (case["kind"] is not None or not incidents)
        extraction_correct += int(correct)
        if not correct:
            failures.append({"text": case["text"], "expected": case["kind"], "actual": observed})
        for incident in incidents:
            for evidence in incident.evidence:
                evidence_total += 1
                evidence_valid += int(case["text"].splitlines()[evidence.line - 1] == evidence.text)
        if "retrieval" in case:
            retrieval_total += 1
            matches = store.search(case["text"])
            top1 += int(bool(matches) and matches[0].id == case["retrieval"])
report = {
    "scope": "Curated synthetic smoke benchmark; no LLM or real-world cause accuracy measured.",
    "extraction": {"correct": extraction_correct, "total": len(examples)},
    "retrieval_top_1": {"correct": top1, "total": retrieval_total},
    "evidence_references": {"valid": evidence_valid, "total": evidence_total},
    "failures": failures,
}
print(json.dumps(report, indent=2))
raise SystemExit(
    0
    if extraction_correct == len(examples)
    and top1 == retrieval_total
    and evidence_valid == evidence_total
    else 1
)
