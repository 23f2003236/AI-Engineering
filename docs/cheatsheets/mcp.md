---
title: MCP 2.x Cheatsheet
tags: [cheatsheet, mcp]
---
# 🔌 Model Context Protocol (MCP 2.x) Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

```python
# Verified MCP Python SDK 2.3.0 (FastMCP -> MCPServer in v2)
from mcp.server.mcpserver import MCPServer
from mcp import Client

srv = MCPServer("atlas-tools")

@srv.tool()
def read_metric(name: str) -> str:
    """Read-only metric lookup."""
    return f"{name}=healthy"

@srv.resource("atlas://docs/policy")
def policy() -> str:
    return "Least privilege enabled."

# In-memory test: async with Client(srv) as c: await c.call_tool("read_metric", {"name": "gw"})
# Run STDIO: srv.run(transport="stdio")  |  Remote: srv.run(transport="streamable-http")
```

| Primitive | Control | Side Effects? |
|---|---|---|
| **Tool** | Model-invoked (user approval for writes) | Possible |
| **Resource** | App/user-selected read-only context | No |
| **Prompt** | User-triggered reusable template | No |

- **Security:** Path sandboxing (`resolve().relative_to(root)`), `SELECT`-only SQL validation, constant-time admin auth, never trust client `user_id` directly.
