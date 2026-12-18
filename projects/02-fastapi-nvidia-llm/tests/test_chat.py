import pytest
from fastapi.testclient import TestClient

from app.config import GatewayConfig
from app.main import create_app


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("ATLAS_MOCK", "1")
    cfg = GatewayConfig.from_env()
    return TestClient(create_app(cfg))


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["mock"] is True


def test_chat_mock_roundtrip(client):
    r = client.post("/v1/chat", json={"message": "RAG kya hai?"})
    assert r.status_code == 200
    body = r.json()
    assert body["reply"] == "MOCK-ANSWER: RAG kya hai?"
    assert body["finish_reason"] == "stop"
    assert body["prompt_tokens"] == 12 and body["completion_tokens"] == 9


def test_chat_validation_rejects_empty(client):
    r = client.post("/v1/chat", json={"message": ""})
    assert r.status_code == 422


def test_chat_rejects_bad_temperature(client):
    r = client.post("/v1/chat", json={"message": "hi", "temperature": 99})
    assert r.status_code == 422


def test_chat_rejects_oversized(client):
    r = client.post("/v1/chat", json={"message": "x" * 8001})
    assert r.status_code == 422


def test_retry_then_success():
    """Mock fail-first mode: gateway retry wrapper pehli 429 ke baad success."""
    from app import transport as t
    from app.resilience import chat_with_retry

    mock = t.MockTransport(fail_first_n=1)
    result = chat_with_retry(lambda: mock.chat(
        {"messages": [{"role": "user", "content": "retry me"}]}
    ), max_attempts=3)
    assert result["choices"][0]["message"]["content"].endswith("retry me")
    assert mock.calls == 2  # pehli attempt fail, doosri success
