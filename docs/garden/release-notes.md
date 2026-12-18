---
title: Model & Framework Release Notes
description: Engineering impact breakdown of verified recent versions across Python, LangChain 1.x, LangGraph 1.x, MCP 2.x, FastAPI/Pydantic v2, and NVIDIA NIM.
date: 2026-12-18
tags:
  - garden
  - release-notes
  - reference
---

# 🧾 Model & Framework Release Notes (Engineering Impact)

Framework changelogs padhkar yeh samajhna mushkil hota hai ki **production code me actually kya break ya improve hota hai**. Neeche sirf [Verified Sources](../verified-sources.md) par tested versions ka practical breakdown hai.

## 1. MCP Python SDK `2.3.0` (`modelcontextprotocol.io`)
- **Kya badla:** `v1.x` ka `FastMCP` class rename hokar `MCPServer` (`from mcp.server.mcpserver import MCPServer`) ho gaya hai, aur tool result errors me `isError` camelCase ki jagah Pythonic `is_error` aur unified `Client` session context use hote hain.
- **Production impact:** Purane blog tutorials copying par `ImportError` aata hai. Atlas Project 07 (`07-mcp-server`) aur Part 12 chapters verified `mcp==2.3.0` par built hain. Streamable HTTP primary network transport hai, aur local CLI tools ke liye `STDIO` standard bana hua hai.

## 2. LangChain `1.7.0` + `langchain-core 1.9.5` (`docs.langchain.com`)
- **Kya badla:** Legacy `AgentExecutor`, `LLMChain`, aur purane `ConversationBufferMemory` classes deprecated/removed path par hain. Current pattern `create_agent`, `@tool` with `Literal`/Pydantic schema constraints, `.with_structured_output(...)`, aur LCEL Runnable composition (`|`) hai.
- **Production impact:** Custom deterministic/mock `BaseChatModel` implementations likhna easy aur predictable hai (Project 05 tests without live keys run karte hain), aur callbacks cleanly `on_llm_start` / `on_tool_end` telemetry capture karte hain.

## 3. LangGraph `1.3.4` (`docs.langchain.com/oss/python/langgraph`)
- **Kya badla:** `StateGraph` + `TypedDict` reducers (`operator.add` / `add_messages`), checkpointers (`InMemorySaver`, SQLite/Postgres savers), aur first-class `interrupt()` + `Command(resume=...)` human-in-the-loop primitives mature ho gaye hain.
- **Production impact:** Long-running research agents crash hone par checkpoints se resume kar sakte hain, aur destructive tool calls (emails, SQL writes, refunds) par execution safely pause hokar human approval wait kar sakti hai (Project 06 verified).

## 4. NVIDIA NIM OpenAI-Compatible API (`docs.api.nvidia.com`)
- **Endpoint & Models Verified (2026-12-18):** Base URL `https://integrate.api.nvidia.com/v1` par `nvidia/nemotron-3.5-bolt-e4b` (chat, HTTP 200) aur `nvidia/nemotron-3.5-embed-1b` (2048-dim embeddings, HTTP 200) verified hain.
- **Production impact:** Kyunki endpoint standard `/chat/completions` aur `/embeddings` follow karta hai, koi bhi FastAPI gateway bina lock-in ke `NVIDIA_BASE_URL` aur `NVIDIA_MODEL` env vars se local Ollama ya cloud vLLM par switch ho sakta hai. Reasoning models par `max_tokens >= 256` rakho taaki thinking tokens output empty na chhodein.

## 5. FastAPI `0.168+` & Pydantic `2.14+` (`fastapi.tiangolo.com`)
- **Kya badla:** Pydantic v1 compatibility shims deprecate ho rahe hain (`dict()` → `model_dump()`, `parse_raw()` → `model_validate_json()`, `orm_mode` → `ConfigDict(from_attributes=True)`).
- **Production impact:** High-throughput JSON validation Rust core (`pydantic-core`) me chalti hai, aur `Annotated[..., Depends(...)]` aliases hamesha module scope par define hone chahiye jab `from __future__ import annotations` active ho.

## 6. MkDocs `1.6.1` & Material `9.8.3` Toolchain Note
- **Kya badla:** Material 9.8.3 builds notice print karte hain ki MkDocs 1.x ecosystem future me successor tools (**Zensical** / **ProperDocs**) ki taraf transition hoga while security fixes May 2027 tak continue rahenge.
- **Production impact:** Hamare `requirements.txt` me sabhi packages exact-pinned hain (`mkdocs==1.6.1`, `mkdocs-material==9.8.3`, plugins pinned) taaki unplanned upstream breaks zero hon. Details: `CONTRIBUTING.md`.
