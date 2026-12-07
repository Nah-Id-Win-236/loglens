import json

import httpx

from loglens.ai import enrich
from loglens.parser import extract_incidents


def test_accepts_only_existing_evidence_lines(monkeypatch):
    monkeypatch.setenv("LOGLENS_OLLAMA_MODEL", "test-model")
    incidents = extract_incidents("KeyError: 'customer_id'")

    def fake_post(url, **kwargs):
        assert url == "http://127.0.0.1:11434/api/chat"
        assert kwargs["trust_env"] is False
        assert kwargs["json"]["stream"] is False
        content = {
            "hypothesis": "A required payload field may be missing.",
            "evidence_lines": [1],
            "checks": ["Inspect the incoming payload."],
        }
        return httpx.Response(
            200,
            json={"message": {"content": json.dumps(content)}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx, "post", fake_post)
    assert "1 hypotheses accepted" in enrich(incidents)
    assert incidents[0].ai.evidence_lines == [1]


def test_rejects_hallucinated_line_references(monkeypatch):
    monkeypatch.setenv("LOGLENS_OLLAMA_MODEL", "test-model")
    content = {
        "hypothesis": "A missing field.",
        "evidence_lines": [999],
        "checks": ["Inspect the payload."],
    }
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, **kwargs: httpx.Response(
            200,
            json={"message": {"content": json.dumps(content)}},
            request=httpx.Request("POST", url),
        ),
    )
    incidents = extract_incidents("KeyError: 'id'")
    assert "1 unavailable or rejected" in enrich(incidents)
    assert incidents[0].ai is None


def test_model_failure_does_not_break_analysis(monkeypatch):
    monkeypatch.setenv("LOGLENS_OLLAMA_MODEL", "test-model")

    def unavailable(*args, **kwargs):
        raise httpx.ConnectError("Ollama is not running")

    monkeypatch.setattr(httpx, "post", unavailable)
    incidents = extract_incidents("ValueError: malformed field")
    assert "1 unavailable or rejected" in enrich(incidents)
    assert incidents[0].checks
