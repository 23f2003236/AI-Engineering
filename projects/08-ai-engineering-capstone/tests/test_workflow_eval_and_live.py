import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from atlas_capstone.api import create_app
from atlas_capstone.cli import main as cli_main
from atlas_capstone.config import Settings
from atlas_capstone.eval import EvalCase, evaluate_assistant
from atlas_capstone.mcp_tools import call_mcp_tool_sync, create_capstone_mcp
from atlas_capstone.rag import TenantRAGStore


@pytest.mark.parametrize(
    "question,expected_phrase",
    [
        ("What is the latency runbook recommendation?", "Latency Runbook"),
        ("What is the security runbook policy?", "Security Runbook"),
        ("How many chunks are indexed in stats?", "chunks"),
    ],
)
def test_workflow_mcp_routes(tmp_path: Path, question: str, expected_phrase: str):
    app = create_app(Settings(mock=True, db_path=str(tmp_path / "mcp_routes.db"), api_keys={"k": "t1"}))
    client = TestClient(app)
    res = client.post("/v1/ask", headers={"X-API-Key": "k"}, json={"question": question})
    assert res.status_code == 200
    body = res.json()
    assert "mcp_tool" in body["steps"]
    assert expected_phrase.lower() in body["answer"].lower()
    app.state.store.close()


def test_workflow_refuse_routes_no_context_and_low_relevance(tmp_path: Path):
    app = create_app(
        Settings(mock=True, db_path=str(tmp_path / "refuse.db"), api_keys={"k": "t1"}, min_relevance=0.9)
    )
    client = TestClient(app)
    # Empty KB -> no_context
    r1 = client.post("/v1/ask", headers={"X-API-Key": "k"}, json={"question": "What is quantum computing?"})
    assert r1.json()["grounded"] is False
    assert r1.json()["refused_reason"] == "no_context"

    # Ingest unrelated doc -> low_relevance
    client.post(
        "/v1/ingest",
        headers={"X-API-Key": "k"},
        json={"documents": [{"source": "ops.md", "text": "Gateway retries transient 429 errors."}]},
    )
    r2 = client.post(
        "/v1/ask",
        headers={"X-API-Key": "k"},
        json={"question": "Gateway retries completely unrelated alpha beta gamma?"},
    )
    assert r2.json()["grounded"] is False
    assert r2.json()["refused_reason"] == "low_relevance"
    app.state.store.close()


def test_mcp_tools_direct_general_runbook_and_kb_stats(tmp_path: Path):
    store = TenantRAGStore(str(tmp_path / "mcp_direct.db"))
    store.ingest("t1", "doc.md", "Hello world")
    srv = create_capstone_mcp(store)
    assert "chunks" in call_mcp_tool_sync(srv, "kb_stats", {"tenant_id": "t1"})
    assert "runbook:general" in call_mcp_tool_sync(srv, "lookup_runbook", {"topic": "unknown"})
    store.close()


def test_eval_assistant_edge_cases_and_config_guard(monkeypatch):
    def fake_ask(*, tenant_id: str, question: str, use_cache: bool = False):
        return {"grounded": False, "citations": [], "answer": "refused"}

    summary = evaluate_assistant(fake_ask, [EvalCase(question="OOS?", expect_refusal=True)], tenant_id="t1")
    assert summary["pass_rate"] == 0.0
    assert summary["refusal_accuracy"] == 1.0

    from atlas_capstone.config import ConfigError

    monkeypatch.setenv("ATLAS_MOCK", "0")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    monkeypatch.delenv("NVIDIA_MODEL", raising=False)
    with pytest.raises(ConfigError):
        Settings.from_env().require_real_mode()


def test_settings_from_env_parses_keys_and_limits(monkeypatch):
    monkeypatch.setenv("ATLAS_MOCK", "true")
    monkeypatch.setenv("ATLAS_API_KEYS", "alpha:t-alpha,beta:t-beta")
    monkeypatch.setenv("ATLAS_RATE_LIMIT_PER_MIN", "42")
    monkeypatch.setenv("ATLAS_MIN_RELEVANCE", "0.45")
    s = Settings.from_env()
    assert s.mock is True
    assert s.api_keys == {"alpha": "t-alpha", "beta": "t-beta"}
    assert s.rate_limit_per_min == 42
    assert s.min_relevance == 0.45


def test_api_eval_cache_bypass_and_cli_demo(tmp_path: Path):
    app = create_app(Settings(mock=True, db_path=str(tmp_path / "ev.db"), api_keys={"k": "t1"}))
    client = TestClient(app)
    client.post("/v1/ingest", headers={"X-API-Key": "k"}, json={"documents": [{"source": "doc.md", "text": "RRF uses k=60."}]})
    ev = client.post(
        "/v1/eval",
        headers={"X-API-Key": "k"},
        json={"cases": [{"question": "What does RRF use?", "expected_source": "doc.md", "expected_term": "60"}]},
    )
    assert ev.status_code == 200
    assert ev.json()["pass_rate"] == 1.0
    assert cli_main(["demo", "--db", str(tmp_path / "cli_demo.db")]) == 0
    app.state.store.close()


def test_end_to_end_happy_path_with_request_id_and_metrics(tmp_path: Path):
    app = create_app(Settings(mock=True, db_path=str(tmp_path / "happy.db"), api_keys={"key-a": "tenant-a"}))
    client = TestClient(app)

    assert client.get("/healthz").json()["status"] == "ok"
    ing = client.post(
        "/v1/ingest",
        headers={"X-API-Key": "key-a", "X-Request-ID": "req-123"},
        json={"documents": [{"source": "nim.md", "text": "NVIDIA NIM uses integrate.api.nvidia.com/v1 endpoint."}]},
    )
    assert ing.status_code == 200
    assert ing.headers["X-Request-ID"] == "req-123"

    ask = client.post(
        "/v1/ask",
        headers={"X-API-Key": "key-a"},
        json={"question": "Which endpoint does NVIDIA NIM use?"},
    )
    assert ask.status_code == 200
    assert ask.json()["grounded"] is True
    assert ask.json()["citations"][0]["source"] == "nim.md"

    metrics = client.get("/v1/metrics", headers={"X-API-Key": "key-a"}).json()
    assert metrics["requests_total"] >= 2
    assert metrics["tenant_chunks"] == 1
    app.state.store.close()


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_capstone_nvidia_smoke(tmp_path: Path):
    settings = Settings(
        mock=False,
        db_path=str(tmp_path / "live_cap.db"),
        api_keys={"live-key": "live-tenant"},
        nvidia_api_key=os.environ["NVIDIA_API_KEY"],
        nvidia_base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        nvidia_model=os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b"),
    )
    app = create_app(settings)
    client = TestClient(app)
    try:
        client.post(
            "/v1/ingest",
            headers={"X-API-Key": "live-key"},
            json={"documents": [{"source": "policy.md", "text": "Atlas deploys hybrid BM25 + dense RAG with RRF k=60."}]},
        )
        res = client.post(
            "/v1/ask",
            headers={"X-API-Key": "live-key"},
            json={"question": "How does Atlas combine BM25 and dense RAG?"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["grounded"] is True
        assert body["mocked"] is False
    finally:
        app.state.store.close()
