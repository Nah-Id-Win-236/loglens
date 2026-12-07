import pytest
from fastapi.testclient import TestClient

from loglens.app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("LOGLENS_OLLAMA_MODEL", raising=False)

    def offline():
        return {"available": False, "model": "test-model", "detail": "Offline test."}

    monkeypatch.setattr("loglens.ai.model_status", offline)
    monkeypatch.setattr("loglens.app.model_status", offline)
    with TestClient(create_app(tmp_path / "test.db"), base_url="http://127.0.0.1") as client:
        yield client
