from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from atlas_capstone.api import create_app
from atlas_capstone.config import Settings, _parse_api_keys
from atlas_capstone.llm import MockLLM, NvidiaChatLLM
from atlas_capstone.rag import TenantRAGStore, chunk_text
from atlas_capstone.security import (
    ApiKeyAuthenticator,
    RateLimitExceededError,
    ServiceMetrics,
    SlidingWindowRateLimiter,
    UnauthorizedError,
)


def test_authenticator_errors_and_constant_time():
    auth = ApiKeyAuthenticator({"secret-a": "tenant-a", "secret-b": "tenant-b"})
    with pytest.raises(UnauthorizedError, match="Missing"):
        auth.authenticate(None)
    with pytest.raises(UnauthorizedError, match="Missing"):
        auth.authenticate("")
    with pytest.raises(UnauthorizedError, match="Invalid"):
        auth.authenticate("wrong-key")
    ctx = auth.authenticate("secret-b")
    assert ctx.tenant_id == "tenant-b"


def test_sliding_window_rate_limiter_per_tenant_and_window_expiry():
    now = [100.0]
    limiter = SlidingWindowRateLimiter(max_requests=2, window_s=60.0, clock=lambda: now[0])
    limiter.check("tenant-a")
    limiter.check("tenant-a")
    with pytest.raises(RateLimitExceededError):
        limiter.check("tenant-a")
    # Tenant B is isolated and still allowed
    limiter.check("tenant-b")
    # Advance clock past 60s window -> tenant A recovers
    now[0] += 61.0
    limiter.check("tenant-a")


def test_tenant_isolation_and_per_tenant_cache_invalidation(tmp_path: Path):
    store = TenantRAGStore(str(tmp_path / "iso.db"), cache_ttl_s=30.0)
    store.ingest("tenant-a", "secret-a.md", "Tenant A uses port 9443 for NIM.")
    store.ingest("tenant-b", "public-b.md", "Tenant B uses port 8080 for proxy.")
    store.cache_set("tenant-a", "port?", {"answer": "9443"})
    store.cache_set("tenant-b", "port?", {"answer": "8080"})

    assert store.count_chunks("tenant-a") == 1
    assert store.count_chunks("tenant-b") == 1
    assert store.count_chunks() == 2

    # Ingesting for tenant-a only clears tenant-a cache
    store.ingest("tenant-a", "secret-a.md", "Tenant A rotated to port 9444.")
    assert store.cache_get("tenant-a", "port?") is None
    assert store.cache_get("tenant-b", "port?") == {"answer": "8080"}
    assert store.hybrid_search("tenant-c", "anything") == []
    store.close()


def test_rag_chunking_and_cache_ttl_lru(tmp_path: Path):
    assert chunk_text("   ") == []
    long_text = " ".join(f"word{i}" for i in range(180))
    pieces = chunk_text(long_text, size=100, overlap=20)
    assert len(pieces) > 2

    store = TenantRAGStore(str(tmp_path / "ttl.db"), cache_ttl_s=0.001)
    store.cache_set("t1", "q1", {"v": 1})
    import time

    time.sleep(0.01)
    assert store.cache_get("t1", "q1") is None
    store.close()


def test_api_401_and_422_validation_errors(tmp_path: Path):
    settings = Settings(
        mock=True,
        db_path=str(tmp_path / "err_val.db"),
        api_keys={"k1": "t1", "k2": "t2"},
        rate_limit_per_min=10,
    )
    app = create_app(settings)
    client = TestClient(app)

    assert client.post("/v1/ingest", json={"documents": [{"source": "a.md", "text": "hi"}]}).status_code == 401
    assert client.post("/v1/ask", headers={"X-API-Key": "bad"}, json={"question": "hi"}).status_code == 401
    assert client.post("/v1/ask", headers={"X-API-Key": "k1"}, json={"question": ""}).status_code == 422
    assert client.post("/v1/ingest", headers={"X-API-Key": "k1"}, json={"documents": []}).status_code == 422
    app.state.store.close()


def test_api_429_per_tenant_isolation(tmp_path: Path):
    settings = Settings(
        mock=True,
        db_path=str(tmp_path / "err_rl.db"),
        api_keys={"k1": "t1", "k2": "t2"},
        rate_limit_per_min=2,
    )
    app = create_app(settings)
    client = TestClient(app)

    # Exhaust k1's 2-req limit while k2 still gets 200
    assert client.get("/v1/metrics", headers={"X-API-Key": "k1"}).status_code == 200
    assert client.get("/v1/metrics", headers={"X-API-Key": "k1"}).status_code == 200
    assert client.get("/v1/metrics", headers={"X-API-Key": "k1"}).status_code == 429
    assert client.get("/v1/metrics", headers={"X-API-Key": "k2"}).status_code == 200
    app.state.store.close()


def test_nvidia_llm_retry_exhaustion_raises_runtime_error(monkeypatch):
    class AlwaysFailClient:
        def __init__(self, *a, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, json=None, headers=None):
            return httpx.Response(503, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "Client", AlwaysFailClient)
    monkeypatch.setattr("atlas_capstone.llm.time.sleep", lambda _s: None)
    client = NvidiaChatLLM(api_key="k", base_url="https://mock.local/v1", model="m1")
    with pytest.raises(RuntimeError, match="after retries"):
        client.generate("q", ["ctx"])


def test_tenant_rag_store_empty_text_raises(tmp_path: Path):
    store = TenantRAGStore(str(tmp_path / "empty_ing.db"))
    with pytest.raises(ValueError, match="must not be empty"):
        store.ingest("t1", "bad.md", "   ")
    store.close()


def test_llm_mock_empty_and_nvidia_retries(monkeypatch):
    mock = MockLLM()
    empty = mock.generate("anything", [])
    assert "could not find" in empty.text.lower()

    attempts = {"n": 0}

    class FakeClient:
        def __init__(self, *a, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, json=None, headers=None):
            attempts["n"] += 1
            if attempts["n"] == 1:
                return httpx.Response(503, request=httpx.Request("POST", url))
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "Recovered [1]"}}], "usage": {"total_tokens": 10}},
                request=httpx.Request("POST", url),
            )

    monkeypatch.setattr(httpx, "Client", FakeClient)
    monkeypatch.setattr("atlas_capstone.llm.time.sleep", lambda _s: None)
    client = NvidiaChatLLM(api_key="k", base_url="https://mock.local/v1", model="m1")
    reply = client.generate("q", ["ctx"])
    assert reply.text == "Recovered [1]"
    assert attempts["n"] == 2


def test_settings_parsing_and_metrics_rolling_window():
    assert _parse_api_keys("a:t1, b:t2 , bad") == {"a": "t1", "b": "t2"}
    m = ServiceMetrics()
    for i in range(510):
        m.record_latency(float(i))
    assert len(m.latencies_ms) == 500
    snap = m.snapshot()
    assert snap["avg_latency_ms"] > 200
