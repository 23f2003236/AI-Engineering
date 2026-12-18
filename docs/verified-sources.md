---
title: Verified Sources & Versions
description: Primary documentation sources, pinned package versions, and verification dates used across AI Engineering Atlas.
tags:
  - foundations
  - reference
---

# ✅ Verified Sources & Versions

AI Engineering Atlas ka core rule: **bina verification ke koi version-sensitive API ya model ID book me nahi jaata.** Neeche verified tools aur unki check dates hain (full execution log repository root ke [SOURCE_REGISTER.md](https://github.com/23f2003236/AI-Engineering/blob/main/SOURCE_REGISTER.md) me hai).

| Technology | Verified Version / Spec | Primary Source | Verified Date | Notes |
|---|---|---|---|---|
| **Python** | `3.12` | [docs.python.org/3](https://docs.python.org/3/) | 2026-12-18 | All core demos & 8 project suites run on 3.12 |
| **MkDocs & Material** | `1.6.1` / `9.8.3` | [squidfunk.github.io/mkdocs-material](https://squidfunk.github.io/mkdocs-material/) | 2026-12-18 | Strict CI build (`mkdocs build --strict`) |
| **NVIDIA NIM API** | `https://integrate.api.nvidia.com/v1` | [docs.api.nvidia.com](https://docs.api.nvidia.com/nim/reference/llm-apis) | 2026-12-18 | Live-verified chat (`nvidia/nemotron-3.5-bolt-e4b`) & embed (`nvidia/nemotron-3.5-embed-1b`); keep `NVIDIA_MODEL` env-configurable |
| **FastAPI & Pydantic** | `0.168+` / `2.14+` | [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) | 2026-12-18 | Pydantic v2 `model_dump()` / `model_validate_json()` |
| **LangChain** | `1.7.0` (`langchain-core 1.9.5`) | [docs.langchain.com](https://docs.langchain.com/) | 2026-12-18 | `create_agent`, `@tool`, `BaseChatModel` verified in Project 05 |
| **LangGraph** | `1.3.4` | [docs.langchain.com/oss/python/langgraph](https://docs.langchain.com/oss/python/langgraph/) | 2026-12-18 | `StateGraph`, `InMemorySaver`, `interrupt()`, `Command` verified in Project 06 |
| **MCP Python SDK** | `2.3.0` (`MCPServer` + `Client`) | [modelcontextprotocol.io](https://modelcontextprotocol.io/) | 2026-12-18 | `FastMCP` renamed to `MCPServer` in v2; Streamable HTTP + STDIO verified in Project 07 |
| **SQLite / PostgreSQL** | `3.x` / `16` + `pgvector` | [postgresql.org/docs](https://www.postgresql.org/docs/) | 2026-12-18 | All 51 SQL exercises executed in SQLite |
