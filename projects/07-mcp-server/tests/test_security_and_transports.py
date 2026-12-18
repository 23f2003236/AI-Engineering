import asyncio
import json
import os
from pathlib import Path

import pytest
from mcp import Client
from starlette.testclient import TestClient

from atlas_mcp.cli import main as cli_main
from atlas_mcp.client import run_assistant_with_mcp
from atlas_mcp.security import (
    PermissionDeniedError,
    SecurityError,
    resolve_safe_path,
    validate_readonly_sql,
    verify_admin_token,
)
from atlas_mcp.server import create_mcp_server


@pytest.mark.parametrize(
    "bad_path",
    [
        "",
        "   ",
        "../secret.txt",
        "notes/../../etc/passwd",
        "..\\..\\windows\\win.ini",
        "./../outside",
        "notes/runbook.md\x00.txt",
        "\x00",
        "/etc/passwd",
    ],
)
def test_path_traversal_and_null_byte_variants_rejected(tmp_path: Path, bad_path: str):
    with pytest.raises(SecurityError):
        resolve_safe_path(tmp_path, bad_path)


def test_symlink_escape_rejected(tmp_path: Path):
    outside = tmp_path / "outside.txt"
    outside.write_text("top-secret", encoding="utf-8")
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    link = sandbox / "escape.txt"
    try:
        link.symlink_to(outside)
    except OSError:
        pytest.skip("Symlink creation requires elevated privileges on this Windows host")
    with pytest.raises(SecurityError):
        resolve_safe_path(sandbox, "escape.txt")


@pytest.mark.parametrize(
    "bad_sql",
    [
        "",
        "   ",
        "DROP TABLE services",
        "DELETE FROM services WHERE 1=1",
        "INSERT INTO services VALUES ('x','o','ok','disabled')",
        "UPDATE services SET status='down'",
        "ALTER TABLE services ADD COLUMN x TEXT",
        "ATTACH DATABASE 'evil.db' AS evil",
        "PRAGMA table_info(services)",
        "SELECT * FROM services; DROP TABLE services",
        "WITH t AS (SELECT 1) DELETE FROM services",
        "CREATE TABLE pwn (a INT)",
    ],
)
def test_sql_injection_and_write_variants_rejected(bad_sql: str):
    with pytest.raises(SecurityError):
        validate_readonly_sql(bad_sql)


def test_sql_cte_and_explicit_limit_allowed():
    cte = validate_readonly_sql("WITH s AS (SELECT name FROM services) SELECT name FROM s")
    assert cte.endswith("LIMIT 50")
    explicit = validate_readonly_sql("SELECT name FROM services LIMIT 3;")
    assert explicit == "SELECT name FROM services LIMIT 3"


def test_admin_token_verification_failures():
    with pytest.raises(PermissionDeniedError):
        verify_admin_token("", "secret")
    with pytest.raises(PermissionDeniedError):
        verify_admin_token("secret", "")
    with pytest.raises(PermissionDeniedError):
        verify_admin_token("wrong-secret", "secret")
    verify_admin_token("secret", "secret")


def test_mcp_tools_search_missing_file_and_assistant_routes(tmp_path: Path):
    server, _ = create_mcp_server(workspace_root=tmp_path, admin_token="tok-1")

    async def _run():
        async with Client(server) as client:
            search_res = await client.call_tool("search_workspace", {"query": "Gateway", "max_hits": 2})
            hits = json.loads(search_res.content[0].text)
            assert hits and any("gateway" in h["text"].lower() for h in hits)

            empty_search = await client.call_tool("search_workspace", {"query": "   "})
            assert empty_search.is_error is True

            missing = await client.call_tool("read_workspace_file", {"relative_path": "notes/missing.md"})
            assert missing.is_error is True

            unknown_svc = await client.call_tool(
                "set_service_fallback",
                {"service": "nonexistent-svc", "fallback_mode": "enabled", "admin_token": "tok-1"},
            )
            assert unknown_svc.is_error is True

    asyncio.run(_run())

    r_runbook = asyncio.run(run_assistant_with_mcp("Read outage runbook", workspace_root=tmp_path))
    assert r_runbook["selected_tool"] == "read_workspace_file"
    assert "On-Call Runbook" in r_runbook["answer"]

    r_search = asyncio.run(run_assistant_with_mcp("Tell me about gateway architecture", workspace_root=tmp_path))
    assert r_search["selected_tool"] == "search_workspace"


def test_streamable_http_app_and_cli_transport_selection(tmp_path: Path, monkeypatch):
    server, _ = create_mcp_server(workspace_root=tmp_path / "http_ws")
    asgi_app = server.streamable_http_app()
    assert any(getattr(r, "path", "") == "/mcp" for r in asgi_app.routes)

    with TestClient(asgi_app) as http_client:
        # Uninitialized POST without MCP headers hits /mcp endpoint cleanly (returns 400/406, not 404)
        resp = http_client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        assert resp.status_code != 404

    called: list[str] = []
    monkeypatch.setattr("mcp.server.mcpserver.MCPServer.run", lambda self, transport="stdio", **kw: called.append(transport))
    assert cli_main(["serve", "--transport", "stdio", "--workspace", str(tmp_path / "cli_ws")]) == 0
    assert cli_main(["serve", "--transport", "streamable-http", "--workspace", str(tmp_path / "cli_ws")]) == 0
    assert called == ["stdio", "streamable-http"]


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_mcp_with_nvidia_summary(tmp_path: Path):
    import urllib.request

    out = asyncio.run(run_assistant_with_mcp("Check service status", workspace_root=tmp_path / "live_ws"))
    payload = json.dumps(
        {
            "model": os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b"),
            "messages": [{"role": "user", "content": f"Summarize in 1 line: {out['answer']}"}],
            "max_tokens": 60,
            "temperature": 0.1,
        }
    ).encode("utf-8")
    base = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
    req = urllib.request.Request(
        f"{base}/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {os.environ['NVIDIA_API_KEY']}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    assert data["choices"][0]["message"]["content"].strip()
