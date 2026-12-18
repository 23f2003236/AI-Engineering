---
title: MCP Python SDK v2 Migration Checklist
description: Breaking changes discovered while building Project 07 on mcp 2.3.0 vs outdated v1 tutorials.
date: 2026-12-12
tags:
  - garden
  - mcp
  - release-notes
---

# 🔌 Note: MCP Python SDK v2 (`2.3.0`) Migration Checklist

## Why Old Tutorials Fail Immediately
Internet par 90% MCP Python guides `mcp==1.x` syntax dikhati hain (`from mcp.server.fastmcp import FastMCP`). Jab beginner fresh environment me `mcp>=2.0` (`2.3.0` verified in Atlas) install karta hai, pehla hi import `ModuleNotFoundError` de deta hai.

## Exact Changes Verified in `mcp==2.3.0`

| Area | Old `1.x` Pattern | Verified `2.x` Pattern | Notes |
|---|---|---|---|
| **Server class** | `FastMCP("name")` from `mcp.server.fastmcp` | `MCPServer("name")` from `mcp.server.mcpserver` | Constructor & `@server.tool()` / `@server.resource()` cleaner typed decorators dete hain |
| **Error flag** | `result.isError` | `result.is_error` | Pythonic snake_case attribute on `CallToolResult` |
| **Network Transport** | Legacy SSE endpoint | Streamable HTTP (`streamable-http`) + `STDIO` | Single unified HTTP endpoint bidirectional messaging support karta hai |
| **In-process Testing** | Manual JSON-RPC loops | `mcp.client.session` / `Client(server)` | Fast deterministic tests without spawning external sockets |

## Runnable Inspection Snippet

```python
import inspect
from mcp.server.mcpserver import MCPServer
import mcp.types as types

server = MCPServer("garden-mcp-check")

@server.tool()
def ping(label: str = "ok") -> str:
    """Simple health ping tool."""
    return f"pong:{label}"

result = types.CallToolResult(
    content=[types.TextContent(type="text", text="pong:ok")],
    is_error=False,
)
print("MCPServer class:", MCPServer.__name__)
print("Tool signature OK:", inspect.signature(ping))
print("CallToolResult is_error field:", result.is_error)
```

## Security Non-Negotiables When Exposing Tools
- **Filesystem tools:** Never join strings naively — `Path(root, user_path).resolve()` chalao, null bytes (`"\x00"`) reject karo, aur `.is_relative_to(root)` enforce karo.
- **SQLite/SQL read tools:** Strip comments, allowlist single `SELECT` / `WITH` AST/statements, reject semicolons + write keywords (`ATTACH`, `PRAGMA`, `DROP`, `INSERT`).
- **Admin routes:** `hmac.compare_digest` use karo so secret validation timing attacks leak na kare.

## Common Migration Pitfalls & Interview Q&A
- **Pitfall 1 — Mixing sync blocking I/O inside async tools:** Agar tool function `async def` hai aur andar synchronous `requests.get()` ya heavy SQLite loop bina `asyncio.to_thread` ke chal raha hai, to poora MCP server event loop stall ho jaata hai aur sibling JSON-RPC pings timeout karne lagte hain.
- **Pitfall 2 — Unbounded stdout prints in STDIO transport:** STDIO mode me server JSON-RPC frames `stdout` par bhejta hai. Agar tumhara code ya imported library `print(...)` debug logs `stdout` par likhe to client JSON parser turant crash ho jaata hai! Always configure logging to `sys.stderr`.
- **Verification Checklist:** Upgrade ke baad in-process `Client` round-trip tests chalao jo `list_tools()`, valid tool calls, path-traversal rejections, SQL injection payloads, aur invalid admin tokens assert karein.

See full codebase: [Project 07 — Secure MCP Server](../../projects/07-mcp-server.md) · [MCP Security & OAuth](../../mcp/mcp-security-and-oauth.md).
