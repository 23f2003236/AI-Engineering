---
title: Part 18 — Industry Projects
description: Eight runnable, test-verified AI Engineering projects with walkthroughs, resume bullets, interview Q&A, and deployment guides.
tags: [projects]
---

# 🛠️ Part 18 — Industry-Level Projects (01–08)

Book ke **aatho (01–08) projects** `projects/` directory me runnable codebases ke roop me implemented hain — har project ka apna `README.md`, Mermaid architecture diagram, `.env.example`, offline mock mode (`ATLAS_MOCK=1`), aur `pytest` suite hai (**total 103 passing tests**).

| # | Project & Walkthrough | Core Stack | Tests |
|---|---|---|---|
| 01 | [Python Engineering Toolkit](01-python-toolkit.md) (`projects/01-python-foundations`) | OOP, typing, CLI, pytest | ✅ 19 passed |
| 02 | [NVIDIA LLM API Gateway](02-nvidia-gateway.md) (`projects/02-fastapi-nvidia-llm`) | FastAPI, NVIDIA NIM, SSE, retries | ✅ 9 passed |
| 03 | [Document RAG Assistant](03-document-rag.md) (`projects/03-document-rag`) | Chunking, embeddings, SQLite vectors, HF Spaces | ✅ 51 passed |
| 04 | [Production Hybrid RAG](04-production-rag.md) (`projects/04-production-rag`) | BM25 + Dense RRF, MMR, cache, golden eval | ✅ 8 passed |
| 05 | [LangChain 1.x App](05-langchain-app.md) (`projects/05-langchain-application`) | `create_agent`, `@tool` Literal, callbacks | ✅ 6 passed |
| 06 | [LangGraph Research Agent](06-langgraph-agent.md) (`projects/06-langgraph-agent`) | `StateGraph`, checkpoints, retry/fallback, `interrupt()` | ✅ 4 passed |
| 07 | [MCP 2.x Server & Client](07-mcp-server.md) (`projects/07-mcp-server`) | `MCPServer`, `Client`, path/SQL/token guards | ✅ 3 passed |
| 08 | [AI Engineering Capstone](08-ai-capstone.md) (`projects/08-ai-engineering-capstone`) | Auth, 429 rate-limit, Hybrid RAG, LangGraph+MCP, Docker | ✅ 3 passed |

## Quick Run Commands

=== "Windows PowerShell"
    ```powershell
    cd projects\08-ai-engineering-capstone
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest -v
    ```

=== "Linux / Bash"
    ```bash
    cd projects/08-ai-engineering-capstone
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    pytest -v
    ```
