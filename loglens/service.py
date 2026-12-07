"""Shared analysis pipeline used by both the HTTP API and command-line tool."""

import time
from uuid import uuid4

from .ai import enrich
from .parser import extract_incidents
from .redaction import redact
from .schemas import Analysis, AnalyzeRequest
from .store import Store, now


def analyze_log(payload: AnalyzeRequest, store: Store) -> Analysis:
    started = time.perf_counter()
    if not payload.text.strip():
        raise ValueError("Paste or upload a non-empty log.")
    if "\x00" in payload.text:
        raise ValueError("Binary files are not supported. Upload a text log.")
    sanitized, count = redact(payload.text)
    incidents = extract_incidents(sanitized)
    if len(incidents) > 100:
        raise ValueError("More than 100 distinct incidents. Submit a smaller log segment.")
    for incident in incidents:
        incident.matches = store.search(f"{incident.kind} {incident.message}")
    status = (
        enrich(incidents)
        if payload.use_ai
        else "Pattern analysis and incident retrieval. Local AI was not requested."
    )
    filename = payload.filename.replace("\\", "/").split("/")[-1]
    filename, _ = redact(filename)
    analysis = Analysis(
        id=uuid4().hex,
        filename=filename or "pasted.log",
        created_at=now(),
        lines=len(sanitized.splitlines()),
        redactions=count,
        sanitized_text=sanitized,
        incidents=incidents,
        ai_status=status,
        duration_ms=round((time.perf_counter() - started) * 1000),
    )
    store.save(analysis)
    return analysis
