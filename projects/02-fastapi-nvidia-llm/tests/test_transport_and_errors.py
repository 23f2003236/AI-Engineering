import json
import os

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import GatewayConfig
from app.main import create_app
from app.resilience import chat_with_retry
from app.transport import (
    LLMAuthError,
    LLMRateLimitError,
    LLMServerError,
    MockTransport,
    RealTransport,
)


def test_real_transport_chat_success_and_errors():
    def handler(request: httpx.Request) -> httpx.Response:
        msg = json.loads(request.content)["messages"][0]["content"]
        if msg == "ok":
            return httpx.Response(200, json={"choices": [{"message": {"content": "hello"}}], "usage": {}})
        if msg == "auth":
            return httpx.Response(401, json={"error": "bad key"})
        if msg == "forbidden":
            return httpx.Response(403, json={"error": "denied"})
        if msg == "rate":
            return httpx.Response(429, headers={"Retry-After": "12"}, json={"error": "slow down"})
        return httpx.Response(503, json={"error": "unavailable"})

    rt = RealTransport(api_key="k", base_url="https://mock.local/v1", model="m1")
    rt._client = httpx.Client(base_url="https://mock.local/v1", transport=httpx.MockTransport(handler))

    assert rt.chat({"messages": [{"role": "user", "content": "ok"}]})["choices"][0]["message"]["content"] == "hello"
    with pytest.raises(LLMAuthError):
        rt.chat({"messages": [{"role": "user", "content": "auth"}]})
    with pytest.raises(LLMAuthError):
        rt.chat({"messages": [{"role": "user", "content": "forbidden"}]})
    with pytest.raises(LLMRateLimitError) as rl:
        rt.chat({"messages": [{"role": "user", "content": "rate"}]})
    assert rl.value.retry_after == 12.0
    with pytest.raises(LLMServerError):
        rt.chat({"messages": [{"role": "user", "content": "down"}]})
    rt._client.close()


def test_real_transport_stream_parses_split_sse_and_skips_bad_json():
    class SplitSSEStream(httpx.SyncByteStream):
        def __iter__(self):
            yield b'data: {"choices":[{"delta":{"content":"Hel"}}]}\n'
            yield b'data: {corrupt-json}\n\n'
            yield b'data: {"choices":[]}\n\n'
            yield b'data: {"choices":[{"delta":{"content":"lo"}}]}\n\ndata: [DONE]\n'

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, stream=SplitSSEStream())

    rt = RealTransport(api_key="k", base_url="https://mock.local/v1", model="m1")
    rt._client = httpx.Client(base_url="https://mock.local/v1", transport=httpx.MockTransport(handler))
    pieces = list(rt.stream({"messages": [{"role": "user", "content": "hi"}]}))
    assert "".join(pieces) == "Hello"
    rt._client.close()


@pytest.mark.parametrize("status,exc_cls", [(401, LLMAuthError), (429, LLMRateLimitError), (502, LLMServerError)])
def test_real_transport_stream_error_mapping(status, exc_cls):
    rt = RealTransport(api_key="k", base_url="https://mock.local/v1", model="m1")
    rt._client = httpx.Client(
        base_url="https://mock.local/v1",
        transport=httpx.MockTransport(lambda _r: httpx.Response(status)),
    )
    with pytest.raises(exc_cls):
        list(rt.stream({"messages": [{"role": "user", "content": "hi"}]}))
    rt._client.close()


def test_resilience_fail_fast_on_auth_and_exhaust_transient():
    calls = {"n": 0}

    def auth_fail():
        calls["n"] += 1
        raise LLMAuthError("bad")

    with pytest.raises(LLMAuthError):
        chat_with_retry(auth_fail, max_attempts=3, base_delay=0.001)
    assert calls["n"] == 1

    mock = MockTransport(fail_first_n=10)
    with pytest.raises(LLMRateLimitError):
        chat_with_retry(lambda: mock.chat({"messages": [{"role": "user", "content": "x"}]}), max_attempts=2, base_delay=0.001)
    assert mock.calls == 2


def test_api_error_mapping_for_chat_and_stream(monkeypatch):
    from app import main as gateway_main

    monkeypatch.setenv("ATLAS_MOCK", "1")
    gateway_main._hits.clear()
    cfg = GatewayConfig.from_env()
    app = create_app(cfg)
    client = TestClient(app)

    # Inject failing chat/stream via monkeypatching MockTransport methods
    monkeypatch.setattr(MockTransport, "chat", lambda self, p: (_ for _ in ()).throw(LLMAuthError("invalid key")))
    r_auth = client.post("/v1/chat", json={"message": "auth-err-route"})
    assert r_auth.status_code == 502

    monkeypatch.setattr(MockTransport, "chat", lambda self, p: (_ for _ in ()).throw(LLMRateLimitError("429", retry_after=7)))
    r_rl = client.post("/v1/chat", json={"message": "rl-err-route"})
    assert r_rl.status_code == 429
    assert "7" in r_rl.json()["detail"]

    monkeypatch.setattr(MockTransport, "chat", lambda self, p: (_ for _ in ()).throw(LLMServerError("503")))
    r_srv = client.post("/v1/chat", json={"message": "srv-err-route"})
    assert r_srv.status_code == 502

    monkeypatch.setattr(MockTransport, "stream", lambda self, p: (_ for _ in ()).throw(LLMAuthError("bad")))
    s_auth = client.post("/v1/chat/stream", json={"message": "stream-auth-err"})
    assert "upstream auth problem" in s_auth.text


def test_config_from_env_rejects_missing_real_credentials(monkeypatch):
    monkeypatch.setenv("ATLAS_MOCK", "0")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("NVIDIA_MODEL", raising=False)
    with pytest.raises(RuntimeError, match="NVIDIA_API_KEY"):
        GatewayConfig.from_env()

    monkeypatch.setenv("NVIDIA_API_KEY", "nvapi-fake-test")
    with pytest.raises(RuntimeError, match="NVIDIA_MODEL"):
        GatewayConfig.from_env()


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_nvidia_nim_gateway_smoke():
    rt = RealTransport(
        api_key=os.environ["NVIDIA_API_KEY"],
        base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        model=os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b"),
        timeout_s=30.0,
    )
    try:
        res = rt.chat({"messages": [{"role": "user", "content": "Reply with OK"}], "max_tokens": 20, "temperature": 0.0})
        assert res["choices"][0]["message"]["content"]
        chunks = list(rt.stream({"messages": [{"role": "user", "content": "Say hi"}], "max_tokens": 20, "temperature": 0.0}))
        assert len("".join(chunks)) > 0
    finally:
        rt._client.close()
