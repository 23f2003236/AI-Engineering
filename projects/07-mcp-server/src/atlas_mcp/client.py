"""MCP 2.x client + practical tool-using assistant loop."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp import Client

from .server import create_mcp_server


def _first_text(content_blocks: list[Any]) -> str:
    for block in content_blocks:
        if hasattr(block, "text") and block.text is not None:
            return str(block.text)
    return ""


async def run_protocol_smoke_test(workspace_root: Path | None = None) -> dict[str, Any]:
    """Connect an MCP Client to the MCPServer in-memory and exercise all primitives."""
    server, _ = create_mcp_server(workspace_root=workspace_root, admin_token="demo-secret")
    async with Client(server) as client:
        tools = await client.list_tools()
        resources = await client.list_resources()
        prompts = await client.list_prompts()

        metrics = await client.call_tool(
            "query_metrics_db",
            {"sql": "SELECT name, status, fallback_mode FROM services ORDER BY name"},
        )
        arch = await client.read_resource("atlas://docs/architecture")
        triage = await client.get_prompt("incident_triage", {"service": "rag-api"})

        return {
            "tools": [t.name for t in tools.tools],
            "resources": [str(r.uri) for r in resources.resources],
            "prompts": [p.name for p in prompts.prompts],
            "metrics_json": _first_text(metrics.content),
            "architecture": arch.contents[0].text if arch.contents else "",
            "triage_prompt": triage.messages[0].content.text if triage.messages else "",
        }


async def run_assistant_with_mcp(question: str, *, workspace_root: Path | None = None) -> dict[str, Any]:
    """A practical assistant loop that discovers MCP tools and routes a user question."""
    server, _ = create_mcp_server(workspace_root=workspace_root, admin_token="demo-secret")
    q = (question or "").strip().lower()
    async with Client(server) as client:
        discovered = [t.name for t in (await client.list_tools()).tools]
        if any(w in q for w in ("incident", "service", "status", "degraded", "metrics")):
            tool_name = "query_metrics_db"
            args = {"sql": "SELECT name, status, fallback_mode FROM services ORDER BY name"}
        elif "runbook" in q or "outage" in q:
            tool_name = "read_workspace_file"
            args = {"relative_path": "notes/runbook.md"}
        else:
            tool_name = "search_workspace"
            args = {"query": "Gateway" if "gateway" in q else "Atlas", "max_hits": 3}

        res = await client.call_tool(tool_name, args)
        output = _first_text(res.content)
        return {
            "discovered_tools": discovered,
            "selected_tool": tool_name,
            "answer": f"[assistant+mcp:{tool_name}] {output}",
        }
