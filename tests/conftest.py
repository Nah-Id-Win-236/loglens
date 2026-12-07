import pytest
from fastapi.testclient import TestClient

from loglens.app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("LOGLENS_OLLAMA_MODEL", raising=False)
    with TestClient(create_app(tmp_path / "test.db"), base_url="http://127.0.0.1") as client:
        yield client
