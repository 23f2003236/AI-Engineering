from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from atlas_capstone.api import create_app
from atlas_capstone.cli import main
from atlas_capstone.config import ConfigError, Settings


def test_auth_rate_limit_and_tenant_isolation(tmp_path: Path):
    settings = Settings(
        mock=True,
        db_path=str(tmp_path / "cap.db"),
        api_keys={"key-a": "tenant-a", "key-b": "tenant-b"},
        rate_limit_per_min=10,
    )
    app = create_app(settings)
    client = TestClient(app)

    assert client.get("/healthz").status_code == 200
    assert client.post("/v1/ask", json={"question": "hello"}).status_code == 401
    assert client.post("/v1/ask", headers={"X-API-Key": "wrong"}, json={"question": "hello"}).status_code == 401

    # Tenant A ingests a secret; Tenant B must NOT retrieve it
    ing = client.post(
        "/v1/ingest",
        headers={"X-API-Key": "key-a"},
        json={"documents": [{"source": "alpha.md", "text": "Tenant A deploys NVIDIA NIM gateways on port 8443."}]},
    )
    assert ing.status_code == 200
    assert ing.json()["chunks"] == 1

    ask_a = client.post(
        "/v1/ask",
        headers={"X-API-Key": "key-a"},
        json={"question": "Which port does Tenant A deploy NVIDIA NIM gateways on?"},
    )
    assert ask_a.status_code == 200
    assert ask_a.json()["grounded"] is True
    assert "8443" in ask_a.json()["answer"]
    assert ask_a.json()["cached"] is False
    assert "X-Request-ID" in ask_a.headers

    # Cached hit for tenant A
    ask_a_cached = client.post(
        "/v1/ask",
        headers={"X-API-Key": "key-a"},
        json={"question": "Which port does Tenant A deploy NVIDIA NIM gateways on?"},
    )
    assert ask_a_cached.json()["cached"] is True

    # Tenant B asks the same question -> isolated & refused
    ask_b = client.post(
        "/v1/ask",
        headers={"X-API-Key": "key-b"},
        json={"question": "Which port does Tenant A deploy NVIDIA NIM gateways on?"},
    )
    assert ask_b.status_code == 200
    assert ask_b.json()["grounded"] is False

    app.state.store.close()


def test_mcp_workflow_eval_metrics_and_rate_limit(tmp_path: Path):
    settings = Settings(
        mock=True,
        db_path=str(tmp_path / "cap2.db"),
        api_keys={"key-a": "tenant-a"},
        rate_limit_per_min=5,
    )
    app = create_app(settings)
    client = TestClient(app)

    client.post(
        "/v1/ingest",
        headers={"X-API-Key": "key-a"},
        json={"documents": [{"source": "gateway.md", "text": "The gateway circuit breaker trips after 5 errors."}]},
    )

    # Triggers MCP tool node inside LangGraph workflow
    mcp_res = client.post(
        "/v1/ask",
        headers={"X-API-Key": "key-a"},
        json={"question": "What does the outage runbook say?", "use_cache": False},
    )
    assert mcp_res.status_code == 200
    assert "mcp_tool" in mcp_res.json()["steps"]
    assert "runbook" in mcp_res.json()["answer"].lower()

    # Evaluation endpoint
    eval_res = client.post(
        "/v1/eval",
        headers={"X-API-Key": "key-a"},
        json={
            "cases": [
                {
                    "question": "When does the gateway circuit breaker trip?",
                    "expected_source": "gateway.md",
                    "expected_term": "5 errors",
                },
                {"question": "Who won the 1998 world cup?", "expect_refusal": True},
            ]
        },
    )
    assert eval_res.status_code == 200
    assert eval_res.json()["pass_rate"] == 1.0
    assert eval_res.json()["refusal_accuracy"] == 1.0

    # Metrics snapshot + rate-limit trigger (limit=5 already nearly exhausted)
    m = client.get("/v1/metrics", headers={"X-API-Key": "key-a"})
    assert m.status_code == 200
    assert m.json()["tool_calls"] >= 1

    # Exceed rate limit
    hit_429 = any(client.get("/v1/metrics", headers={"X-API-Key": "key-a"}).status_code == 429 for _ in range(5))
    assert hit_429 is True
    app.state.store.close()


def test_real_mode_guard_and_cli():
    with pytest.raises(ConfigError):
        Settings(mock=False, nvidia_api_key="nvapi-REPLACE_WITH_YOUR_KEY").require_real_mode()
    assert main(["demo"]) == 0
