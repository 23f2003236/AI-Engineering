import json

import pytest
from fastapi.testclient import TestClient

from app.config import GatewayConfig
from app.main import create_app


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("ATLAS_MOCK", "1")
    cfg = GatewayConfig.from_env()
    from app import main as gateway_main

    gateway_main._hits.clear()          # in-process limiter ka fresh state
    return TestClient(create_app(cfg))


def _events(text: str) -> list[dict]:
    events = []
    for line in text.splitlines():
        if line.startswith("data: "):
            events.append(json.loads(line[len("data: "):]))
    return events


def test_stream_shape_and_content(client):
    r = client.post("/v1/chat/stream", json={"message": "hello atlas"})
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    assert r.headers["x-accel-buffering"] == "no"
    events = _events(r.text)
    deltas = "".join(e["delta"] for e in events if "delta" in e)
    assert deltas == "MOCK-ANSWER: hello atlas"
    assert events[-1]["done"] is True


def test_stream_validation(client):
    r = client.post("/v1/chat/stream", json={"message": ""})
    assert r.status_code == 422


def test_stream_rate_limit(client):
    for _ in range(20):  # limit 20 per window — SAME key/message
        client.post("/v1/chat/stream", json={"message": "load"})
    r = client.post("/v1/chat/stream", json={"message": "load"})
    assert r.status_code == 429
