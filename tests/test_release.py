import json

from loglens.cli import main
from loglens.parser import extract_incidents


def test_jsonl_traceback_keeps_physical_evidence():
    record = {
        "level": "error",
        "message": "checkout failed",
        "exc_info": 'Traceback (most recent call last):\n  File "checkout.py", line 42, in create_order\nKeyError: user_id',
    }
    text = "INFO worker started\n" + json.dumps(record)
    incidents = extract_incidents(text)
    assert len(incidents) == 1
    assert incidents[0].kind == "KeyError"
    assert incidents[0].evidence[0].line == 2
    assert incidents[0].evidence[0].text == text.splitlines()[1]


def test_jsonl_info_does_not_misclassify_quoted_error():
    assert not extract_incidents(
        json.dumps({"level": "INFO", "message": "The documentation mentions ERROR messages."})
    )


def test_jsonl_nested_exception_and_duplicate_groups():
    line = json.dumps(
        {
            "levelname": "ERROR",
            "message": "worker failed",
            "exception": {"type": "ValueError", "message": "invalid quantity"},
        }
    )
    incidents = extract_incidents(line + "\n" + line)
    assert len(incidents) == 1
    error = next(i for i in incidents if i.kind == "ValueError")
    assert error.occurrences == 2
    assert {e.line for e in error.evidence} == {1, 2}


def test_export_matches_saved_analysis_and_redacts(client):
    result = client.post("/api/analyses", json={"text": "ERROR token=do-not-export-me"}).json()
    url = f"/api/analyses/{result['id']}/export"
    exported = client.get(url, params={"format": "json"})
    assert exported.status_code == 200
    assert exported.json() == result
    assert "attachment;" in exported.headers["content-disposition"]
    text = client.get(url).text
    assert "do-not-export-me" not in text
    assert "REDACTED" in text
    assert client.get(url, params={"format": "html"}).status_code == 422
    assert client.get("/api/analyses/missing/export").status_code == 404


def test_cli_writes_json_without_printing_original_secret(tmp_path, capsys):
    log = tmp_path / "worker.log"
    log.write_text("ERROR password=not-for-the-report\nKeyError: user_id", encoding="utf8")
    output = tmp_path / "report.json"
    code = main(
        [
            "analyze",
            str(log),
            "--db",
            str(tmp_path / "cli.db"),
            "--format",
            "json",
            "--output",
            str(output),
        ]
    )
    assert code == 0
    assert not capsys.readouterr().out
    result = json.loads(output.read_text())
    assert result["filename"] == "worker.log"
    assert "not-for-the-report" not in output.read_text()
    assert result["incidents"]


def test_cli_utf16_and_missing_file(tmp_path, capsys):
    log = tmp_path / "utf16.log"
    log.write_text("IndexError: list index out of range", encoding="utf16")
    assert main(["analyze", str(log), "--db", str(tmp_path / "cli.db")]) == 0
    assert "IndexError" in capsys.readouterr().out
    assert main(["analyze", str(tmp_path / "missing.log")]) == 2
    assert "loglens:" in capsys.readouterr().err


def test_cloud_models_are_never_called(monkeypatch):
    from loglens.ai import enrich, model_status

    monkeypatch.setenv("LOGLENS_OLLAMA_MODEL", "some-model:cloud")
    assert model_status()["available"] is False
    incidents = extract_incidents("KeyError: id")
    assert "not configured" in enrich(incidents)
    assert incidents[0].ai is None


def test_model_status_checks_installed_model(monkeypatch):
    import httpx

    from loglens.ai import DEFAULT_MODEL, model_status

    monkeypatch.delenv("LOGLENS_OLLAMA_MODEL", raising=False)
    monkeypatch.setattr(
        httpx,
        "get",
        lambda url, **kwargs: httpx.Response(
            200, json={"models": [{"name": DEFAULT_MODEL}]}, request=httpx.Request("GET", url)
        ),
    )
    assert model_status()["available"] is True


def test_redaction_preserves_json_and_masks_quoted_spaces():
    from loglens.redaction import redact

    original = json.dumps(
        {"level": "ERROR", "message": "KeyError: user_id", "password": "a secret with spaces"}
    )
    cleaned, count = redact(original)
    assert json.loads(cleaned)["password"] == "[REDACTED]"
    assert "secret with spaces" not in cleaned
    assert count == 1
    again, count = redact(cleaned)
    assert again == cleaned
    assert count == 0
    assert extract_incidents(cleaned)[0].kind == "KeyError"


def test_redaction_handles_escaped_quotes_in_json_secret():
    from loglens.redaction import redact

    text = json.dumps({"api_key": 'secret "quoted" value'})
    cleaned, _ = redact(text)
    assert json.loads(cleaned)["api_key"] == "[REDACTED]"
