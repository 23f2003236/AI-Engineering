---
title: Engineering TILs (Today I Learned)
description: Real production debugging lessons and subtle framework gotchas discovered while building AI Engineering Atlas.
date: 2026-12-18
tags:
  - garden
  - debugging
---

# 💡 Engineering TILs — Real Bugs jo Humne Khud Catch Kiye

Yeh tips tutorials me nahi milti — yeh actual code run aur test karte waqt nikli hain:

### 1. FastAPI + `from __future__ import annotations` inside `create_app()`
- **Bug:** Agar tum `Pipe = Annotated[Service, Depends(get_service)]` ko `create_app()` function ke andar define karo jab file me `from __future__ import annotations` on ho, to FastAPI stringified annotation resolve nahi kar paata aur har route par `422 Unprocessable Content` deta hai!
- **Fix:** Dependency `Annotated[...]` aliases hamesha **module scope** par rakho (Project 04 `src/prod_rag/api.py` me yahi real bug fix kiya gaya).

### 2. MCP Python SDK v2 (`2.3.0`) Breaking Changes
- **Gotcha:** `mcp>=2.0` ne `FastMCP` ko `MCPServer` (`from mcp.server.mcpserver import MCPServer`) rename kiya hai aur `CallToolResult.isError` ko snake_case `is_error` banaya hai.
- **Fix:** Always verify installed SDK version before copying older `mcp<2` snippets.

### 3. NVIDIA NIM Reasoning Models aur `max_tokens`
- **Gotcha:** `nvidia/nemotron-3.5-lightning-30b-a3b` jaise reasoning models pehle `reasoning_content` emit karte hain. Agar `max_tokens=20` rakho to poora budget thinking me khatam ho jaata hai aur `message.content` `None` aata hai!
- **Fix:** Reasoning models par sufficient `max_tokens` (256+) do, ya fast non-reasoning tasks ke liye `nvidia/nemotron-3.5-bolt-e4b` jaise direct chat models use karo.

### 4. `AnswerCache` TTL + `invalidate()` Count
- **Gotcha:** Lazy TTL expiration sirf `get()` par expired entry delete karta hai; `invalidate()` se pehle expired entries abhi bhi dict me padi ho sakti hain.
- **Fix:** Periodic sweep ya `len()` check me expiry guard rakho, aur har document write/delete par `cache.invalidate()` call karo taaki deleted docs cite na hon.

### 5. MkDocs `pymdownx` 14 Breaking Change
- **Gotcha:** `pymdownx.superfences.mermaid_format` pymdownx 14 me remove ho gaya — strict builds `fence_code_format` expect karte hain.
