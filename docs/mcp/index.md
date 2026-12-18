---
title: Part 12 — Model Context Protocol
---

# Part 12 — Model Context Protocol (MCP)

**Is part ka mission:** MCP ek **open standard** hai jo LLM applications ko tools/resources/
prompts ke saath standardised tarika deta hai — "USB-C for AI tools". Tum Agent SDKs,
Claude-style clients, IDE assistants — sab me same MCP server plug kar sakte ho. Is part
me protocol ko first principles se samajhte hain aur working server + client banate hain.

## Chapter

[MCP Fundamentals](mcp-fundamentals.md) — architecture (host/client/server), primitives
(tools/resources/prompts), lifecycle, transports (STDIO, Streamable HTTP), security,
permission boundaries, FastMCP server code, client code, debugging, version compatibility.

## Source-of-truth discipline

MCP spec actively evolve hota hai (2024-11 → 2025-06+ revisions; Streamable HTTP ne SSE
transport replace kiya). Is chapter ka code **current Python SDK** (FastMCP) pattern par
hai — implement karne se pehle:

- Spec: [modelcontextprotocol.io](https://modelcontextprotocol.io/) (verified 2026-12-18)
- Python SDK docs: [py.sdk.modelcontextprotocol.io](https://py.sdk.modelcontextprotocol.io/)
- SDK version pin karo (`pip show mcp`) aur CHANGELOG scan karo.

## Is part ke baad tumhe kya hona chahiye

1. Host/Client/Server roles ka clear mental model.
2. FastMCP se tools + resources + prompts expose karna (STDIO + Streamable HTTP).
3. Client se server ko connect karke tools list/call karna.
4. Security posture: least privilege, input validation, permission boundaries.
5. Protocol version compatibility ka practical handling.

**Shuru karo:** [MCP Fundamentals →](mcp-fundamentals.md)
