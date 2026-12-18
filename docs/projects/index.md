---
title: Part 18 — Industry Projects
description: Eight runnable, test-verified AI Engineering projects with walkthroughs, resume bullets, interview Q&A, and deployment guides.
tags: [projects]
---

# 🛠️ Part 18 — Industry-Level Projects (01–08)

Book ke **aatho (01–08) projects** `projects/` directory me runnable codebases ke roop me implemented hain — har project ka apna `README.md`, Mermaid architecture diagram, `.env.example`, offline mock mode (`ATLAS_MOCK=1`), `>= 80%` `pytest-cov` coverage gate, aur `@pytest.mark.live` NVIDIA NIM smoke test hai.

<div id="atlas-projects-table" markdown="1">

| # | Project & Walkthrough | Core Stack | Tests |
|---|---|---|---|
| 01 | [Python Engineering Toolkit](01-python-toolkit.md) (`projects/01-python-foundations`) | OOP, typing, CLI, pytest | ✅ 23 passed (99% cov) |
| 02 | [NVIDIA LLM API Gateway](02-nvidia-gateway.md) (`projects/02-fastapi-nvidia-llm`) | FastAPI, NVIDIA NIM, SSE, retries | ✅ 17 passed (96% cov) |
| 03 | [Document RAG Assistant](03-document-rag.md) (`projects/03-document-rag`) | Chunking, embeddings, SQLite vectors, HF Spaces | ✅ 52 passed (92% cov) |
| 04 | [Production Hybrid RAG](04-production-rag.md) (`projects/04-production-rag`) | BM25 + Dense RRF, MMR, cache, golden eval | ✅ 27 passed (95% cov) |
| 05 | [LangChain 1.x App](05-langchain-app.md) (`projects/05-langchain-application`) | `create_agent`, `@tool` Literal, callbacks | ✅ 13 passed (96% cov) |
| 06 | [LangGraph Research Agent](06-langgraph-agent.md) (`projects/06-langgraph-agent`) | `StateGraph`, checkpoints, retry/fallback, `interrupt()` | ✅ 13 passed (96% cov) |
| 07 | [MCP 2.x Server & Client](07-mcp-server.md) (`projects/07-mcp-server`) | `MCPServer`, `Client`, path/SQL/token guards | ✅ 28 passed (98% cov) |
| 08 | [AI Engineering Capstone](08-ai-capstone.md) (`projects/08-ai-engineering-capstone`) | Auth, 429 rate-limit, Hybrid RAG, LangGraph+MCP, Docker | ✅ 22 passed (97% cov) |

</div>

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
