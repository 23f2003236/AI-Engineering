import asyncio
import json
from pathlib import Path

import pytest
from mcp import Client

from atlas_mcp.cli import main
from atlas_mcp.client import run_assistant_with_mcp, run_protocol_smoke_test
from atlas_mcp.security import PermissionDeniedError, SecurityError, resolve_safe_path, validate_readonly_sql
from atlas_mcp.server import create_mcp_server


def test_security_guards(tmp_path: Path):
    safe = resolve_safe_path(tmp_path, "notes/runbook.md")
    assert safe == (tmp_path / "notes" / "runbook.md").resolve()

    with pytest.raises(SecurityError):
        resolve_safe_path(tmp_path, "../../etc/passwd")
    with pytest.raises(SecurityError):
        resolve_safe_path(tmp_path, str(tmp_path / "abs.txt"))

    sql = validate_readonly_sql("SELECT name FROM services")
    assert "LIMIT 50" in sql

    for bad_sql in (
        "DROP TABLE services",
        "DELETE FROM services",
        "SELECT 1; DROP TABLE services",
        "PRAGMA table_info(services)",
    ):
        with pytest.raises(SecurityError):
            validate_readonly_sql(bad_sql)


def test_mcp_protocol_lifecycle_and_permission_boundaries(tmp_path: Path):
    server, ctx = create_mcp_server(workspace_root=tmp_path, admin_token="secret-42")

    async def _exercise():
        async with Client(server) as client:
            tools = await client.list_tools()
            assert {t.name for t in tools.tools} == {
                "read_workspace_file",
                "search_workspace",
                "query_metrics_db",
                "set_service_fallback",
            }

            # Read resource + prompt
            res = await client.read_resource("atlas://docs/security-policy")
            assert "resolve_safe_path" in res.contents[0].text
            prm = await client.get_prompt("incident_triage", {"service": "gateway"})
            assert "gateway" in prm.messages[0].content.text

            # Safe tool call succeeds
            rows_res = await client.call_tool("query_metrics_db", {"sql": "SELECT name, status FROM services"})
            rows = json.loads(rows_res.content[0].text)
            assert len(rows) == 2

            # Path traversal blocked at protocol boundary
            trav = await client.call_tool("read_workspace_file", {"relative_path": "../outside.txt"})
            assert trav.is_error is True

            # Destructive SQL blocked at protocol boundary
            bad_sql = await client.call_tool("query_metrics_db", {"sql": "DELETE FROM services"})
            assert bad_sql.is_error is True

            # Privileged write without valid admin_token fails
            denied = await client.call_tool(
                "set_service_fallback",
                {"service": "gateway", "fallback_mode": "enabled", "admin_token": "wrong"},
            )
            assert denied.is_error is True

            # Privileged write WITH valid admin_token succeeds
            allowed = await client.call_tool(
                "set_service_fallback",
                {"service": "gateway", "fallback_mode": "enabled", "admin_token": "secret-42"},
            )
            assert allowed.is_error is False
            assert "fallback_mode=enabled" in allowed.content[0].text

    asyncio.run(_exercise())
    assert any("set_service_fallback:gateway=enabled" in e for e in ctx.audit_log)


def test_smoke_test_assistant_and_cli(tmp_path: Path):
    smoke = asyncio.run(run_protocol_smoke_test(workspace_root=tmp_path / "smoke"))
    assert "query_metrics_db" in smoke["tools"]
    assert "atlas://docs/architecture" in smoke["resources"]

    ans = asyncio.run(run_assistant_with_mcp("Check service status", workspace_root=tmp_path / "asst"))
    assert ans["selected_tool"] == "query_metrics_db"
    assert "rag-api" in ans["answer"]

    assert main(["demo", "--workspace", str(tmp_path / "cli")]) == 0
    assert main(["ask", "Check runbook outage steps", "--workspace", str(tmp_path / "cli")]) == 0
