"""MCP 2.x tool server embedded cleanly for the Capstone assistant."""
from __future__ import annotations

import asyncio
import json

from mcp import Client
from mcp.server.mcpserver import MCPServer

from .rag import TenantRAGStore

RUNBOOKS = {
    "outage": "P1 Runbook: Check /healthz, verify fallback provider status, and inspect rate-limit 429 spikes.",
    "latency": "Latency Runbook: Verify answer cache hit rate and reduce top_k or upstream timeout.",
    "security": "Security Runbook: Rotate API keys every 90 days and audit tenant isolation boundaries.",
}


def create_capstone_mcp(store: TenantRAGStore) -> MCPServer:
    server = MCPServer(name="capstone-mcp-tools")

    @server.tool()
    def kb_stats(tenant_id: str) -> str:
        """Return indexed chunk count for a tenant."""
        count = store.count_chunks(tenant_id=tenant_id)
        return json.dumps({"tenant_id": tenant_id, "chunks": count})

    @server.tool()
    def lookup_runbook(topic: str) -> str:
        """Fetch operational runbook guidance for outage, latency, or security."""
        key = (topic or "").strip().lower()
        for name, text in RUNBOOKS.items():
            if name in key:
                return f"[runbook:{name}] {text}"
        return "[runbook:general] Check /v1/metrics and /healthz first."

    return server


async def call_mcp_tool(server: MCPServer, tool_name: str, args: dict) -> str:
    async with Client(server) as client:
        res = await client.call_tool(tool_name, args)
        for blk in res.content:
            if hasattr(blk, "text") and blk.text is not None:
                return str(blk.text)
    return ""


def call_mcp_tool_sync(server: MCPServer, tool_name: str, args: dict) -> str:
    return asyncio.run(call_mcp_tool(server, tool_name, args))
