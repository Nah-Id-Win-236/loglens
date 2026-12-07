import pytest

from loglens.parser import extract_incidents
from loglens.redaction import redact
from loglens.store import Store


def test_repeated_tracebacks_group_without_double_counting_preambles(client):
    sample = client.get("/api/samples").json()[0]
    result = client.post("/api/analyses", json={"text": sample["text"]})
    assert result.status_code == 201
    body = result.json()
    key_errors = [i for i in body["incidents"] if i["kind"] == "KeyError"]
    assert len(key_errors) == 1
    assert key_errors[0]["occurrences"] == 2
    assert "LogError" not in {i["kind"] for i in body["incidents"]}
    assert body["redactions"] >= 1
    for incident in body["incidents"]:
        for evidence in incident["evidence"]:
            assert evidence["text"] == body["sanitized_text"].splitlines()[evidence["line"] - 1]


def test_different_failing_frames_are_not_merged():
    text = "\n".join(
        [
            "Traceback (most recent call last):",
            '  File "a.py", line 4, in fetch',
            "KeyError: 'id'",
            "Traceback (most recent call last):",
            '  File "b.py", line 4, in fetch',
            "KeyError: 'id'",
        ]
    )
    assert len(extract_incidents(text)) == 2


@pytest.mark.parametrize(
    "text,expected",
    [
        ("2026-01-01 ERROR request failed with status 500", "LogError"),
        ("WARNING cache is cold", "LogWarning"),
        ("sqlite3.OperationalError: database is locked", "OperationalError"),
        ("json.decoder.JSONDecodeError: Expecting value", "JSONDecodeError"),
        ("ModuleNotFoundError: No module named 'pandas'", "ModuleNotFoundError"),
        ("Exception: something unexpected happened", "Exception"),
    ],
)
def test_extracts_common_shapes(text, expected):
    incident = extract_incidents(text)[0]
    assert incident.kind == expected
    assert incident.evidence[0].line == 1


def test_non_errors_are_not_invented():
    assert extract_incidents("INFO worker started\nINFO processed 42 rows\n") == []
    assert extract_incidents("a normal sentence about errors and exceptions") == []


@pytest.mark.parametrize(
    "text,secret",
    [
        ("authorization: Bearer abc123.private-token", "abc123.private-token"),
        ('{"password":"hunter-two"}', "hunter-two"),
        ("API_KEY=super-secret-value", "super-secret-value"),
        ("contact=dev@example.com", "dev@example.com"),
        ("postgres://demo:password@localhost/db", "demo:password"),
        ('File "C:\\Users\\Example Person\\project\\app.py"', "Example Person"),
        ('File "/home/alice/app/main.py"', "/home/alice/"),
        ("token=abc-private-token", "abc-private-token"),
    ],
)
def test_common_secrets_are_redacted(text, secret):
    output, count = redact(text)
    assert secret not in output
    assert count > 0
    assert output.count("\n") == text.count("\n")


def test_unknown_errors_do_not_claim_a_root_cause():
    incident = extract_incidents("CustomException: opaque failure")[0]
    assert "insufficient" in incident.hypothesis


def test_original_secrets_never_reach_storage(client):
    secret = "not-for-the-database-1234"
    result = client.post("/api/analyses", json={"text": f"ERROR api_key={secret}"}).json()
    saved = client.get(f"/api/analyses/{result['id']}").text
    assert secret not in saved
    assert "REDACTED" in saved


@pytest.mark.parametrize("text", [" ", "x" * 200001, "binary\x00data"])
def test_rejects_invalid_logs(client, text):
    assert client.post("/api/analyses", json={"text": text}).status_code == 422


def test_resolution_becomes_searchable_and_updates_idempotently(client):
    analysis = client.post(
        "/api/analyses", json={"text": "ValueError: invalid frobnicator setting"}
    ).json()
    incident = analysis["incidents"][0]
    url = f"/api/analyses/{analysis['id']}/incidents/{incident['id']}/resolution"
    assert (
        client.post(
            url, json={"resolution": "Adjusted frobnicator setting to the supported value."}
        ).status_code
        == 200
    )
    updated = "Validated frobnicator setting at the input boundary."
    assert client.post(url, json={"resolution": updated}).status_code == 200
    cases = client.get("/api/cases").json()
    user_cases = [c for c in cases if c["source"] == "user"]
    assert len(user_cases) == 1
    assert user_cases[0]["resolution"] == updated
    matches = client.get("/api/cases", params={"q": "invalid frobnicator setting"}).json()
    assert matches[0]["source"] == "user"
    assert matches[0]["resolution"] == updated


def test_resolution_is_redacted(client):
    analysis = client.post("/api/analyses", json={"text": "KeyError: 'configuration'"}).json()
    url = f"/api/analyses/{analysis['id']}/incidents/{analysis['incidents'][0]['id']}/resolution"
    result = client.post(
        url, json={"resolution": "Set password=do-not-save-this and restarted the demo."}
    )
    assert result.status_code == 200
    assert "do-not-save-this" not in result.text
    assert "do-not-save-this" not in client.get("/api/cases").text


def test_history_reopens_the_same_analysis(client):
    body = client.post(
        "/api/analyses",
        json={"text": "IndexError: list index out of range", "filename": "demo.log"},
    ).json()
    history = client.get("/api/analyses").json()
    assert history[0]["id"] == body["id"]
    assert client.get(f"/api/analyses/{body['id']}").json() == body


def test_missing_resources_and_short_resolutions(client):
    assert client.get("/api/analyses/missing").status_code == 404
    assert (
        client.post(
            "/api/analyses/missing/incidents/missing/resolution",
            json={"resolution": "A sufficiently detailed verified fix."},
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/analyses/missing/incidents/missing/resolution", json={"resolution": "short"}
        ).status_code
        == 422
    )


def test_same_origin_and_host_boundaries(client):
    payload = {"text": "KeyError: 'demo'"}
    assert (
        client.post(
            "/api/analyses", json=payload, headers={"origin": "https://unrelated.example"}
        ).status_code
        == 403
    )
    assert client.get("/api/health", headers={"host": "attacker.example"}).status_code == 400
    assert client.get("/api/health", headers={"host": "[::2]:8000"}).status_code == 400
    assert (
        client.post(
            "/api/analyses", json=payload, headers={"origin": "http://127.0.0.1"}
        ).status_code
        == 201
    )


def test_size_boundaries_and_distinct_group_limit(client):
    assert (
        client.post(
            "/api/analyses", content=b"x" * 1500001, headers={"content-type": "application/json"}
        ).status_code
        == 413
    )
    text = "\n".join(
        f"KeyError: 'unique_{chr(65 + i // 26)}{chr(65 + i % 26)}'" for i in range(101)
    )
    assert client.post("/api/analyses", json={"text": text}).status_code == 422


def test_unconfigured_ai_falls_back_explicitly(client):
    result = client.post(
        "/api/analyses", json={"text": "TypeError: unsupported operand", "use_ai": True}
    )
    assert result.status_code == 201
    assert "not configured" in result.json()["ai_status"]
    assert result.json()["incidents"][0]["ai"] is None


def test_static_app_and_api_documentation(client):
    assert client.get("/").status_code == 200
    assert "Find the signal" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
    assert "script-src 'self'" in client.get("/").headers["content-security-policy"]
    assert client.get("/openapi.json").status_code == 200


def test_database_connections_are_released(tmp_path):
    path = tmp_path / "closed.db"
    store = Store(path)
    store.search("missing field")
    store.history()
    # On Windows an unclosed SQLite connection prevents renaming/removing its file.
    path.rename(tmp_path / "moved.db")


def test_multiline_private_key_keeps_evidence_line_numbers():
    text = "-----BEGIN PRIVATE KEY-----\nsensitive-key-content\n-----END PRIVATE KEY-----\nKeyError: 'id'"
    cleaned, count = redact(text)
    assert count == 1
    assert "sensitive-key-content" not in cleaned
    assert extract_incidents(cleaned)[0].evidence[0].line == 4


def test_api_reference_is_self_contained(client):
    reference = client.get("/docs")
    assert reference.status_code == 200
    assert "/openapi.json" in reference.text
    assert "cdn.jsdelivr" not in reference.text
