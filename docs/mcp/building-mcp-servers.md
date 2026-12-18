---
title: Building Production MCP Servers (SDK 2.x)
description: Building MCPServer tools, resources, prompts, STDIO and Streamable HTTP transports, and in-memory Client integration in Python.
tags: [mcp, python]
status: evergreen
difficulty: intermediate
colab: notebooks/12_mcp_client.ipynb
---

# 🔨 Building MCP 2.x Servers & Clients from Scratch

## 1. Problem Pehle
Har IDE, chat client, aur custom agent ke liye alag REST/SDK wrapper likhna waste hai. **MCP Python SDK 2.x (`mcp==2.3.0`)** me tum ek baar `MCPServer` likh kar STDIO (local CLI/desktop host) aur Streamable HTTP (remote microservice) dono par expose kar sakte ho!

## 2. Two Complete Server Archetypes
1. **Local Knowledge Workspace Server (STDIO):** `read_workspace_file`, `search_workspace`, `atlas://docs/*` resources.
2. **Remote Analytics Server (Streamable HTTP):** `query_metrics_db` (read-only SQL), `incident_triage` prompts.

```mermaid
flowchart LR
    Host["MCP Client / Agent"] <-->|"STDIO or Streamable HTTP"| Srv["MCPServer('atlas-tools')"]
    Srv --> T["@server.tool()"]
    Srv --> R["@server.resource()"]
    Srv --> P["@server.prompt()"]
```

## 3. Hands-on Code (Verified `mcp==2.3.0` Complete Server + Client)

```python
import asyncio
from mcp import Client
from mcp.server.mcpserver import MCPServer

server = MCPServer("notes-mcp")
NOTES = {"rag": "Use BM25 + dense RRF(k=60)."}

@server.tool()
def search_note(topic: str) -> str:
    """Look up an engineering note by topic key."""
    return NOTES.get(topic.lower().strip(), "Note not found.")

@server.resource("atlas://notes/index")
def list_notes() -> str:
    """Read-only list of available note topics."""
    return ", ".join(sorted(NOTES))

async def demo():
    async with Client(server) as client:
        print("Tools:", [t.name for t in (await client.list_tools()).tools])
        res = await client.call_tool("search_note", {"topic": "rag"})
        print("Call :", res.content[0].text, "| is_error:", res.is_error)

if __name__ == "__main__":
    asyncio.run(demo())
```

## 4. Interview Q&A

**Q1. MCP me STDIO vs Streamable HTTP transport kab choose karte ho?**
*Answer:* Local developer tools/CLI/IDE plugins ke liye STDIO (subprocess isolation, zero port management); multi-user remote cloud servers ke liye Streamable HTTP (load balancers, TLS, OAuth auth). STDIO servers me `stdout` strictly JSON-RPC frames ke liye reserve hota hai — accidental `print()` debugging protocol corrupt kar deti hai, isliye logs hamesha `stderr` par likho.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Building MCP Servers Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "MCP Python SDK 2.x me tool execution failure flag kis attribute me hota hai?",
        "options": ["result.is_error", "result.failed_flag", "result.http_500"],
        "answer": 0,
        "explain": "mcp>=2.0 uses snake_case `CallToolResult.is_error`."
      }
    ]
  }
  </script>
</div>

**Related:** [MCP Fundamentals](mcp-fundamentals.md) · [MCP Security](mcp-security-and-oauth.md) · [Project 07 MCP Server](../projects/07-mcp-server.md)
