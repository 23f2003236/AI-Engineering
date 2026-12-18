---
title: Part 18 — Industry Projects
---

# Part 18 — Industry-Level Projects

**Is part ka mission:** Book ke **aatho (01–08) projects** `projects/` directory me actual runnable codebases ke roop me implemented hain — README, architecture diagrams, `.env.example`, Windows/Linux commands, mock mode (no API key required), aur verified `pytest` suites ke saath.

## Project catalog

| # | Project | Skills | Status |
|---|---|---|---|
| 01 | `projects/01-python-foundations` — Python Engineering Toolkit (`atlas_textkit`) | OOP, typing, packaging, CLI, pytest | ✅ Implemented + 19 tests passed |
| 02 | `projects/02-fastapi-nvidia-llm` — NVIDIA LLM API Gateway | FastAPI, Pydantic, NVIDIA API, SSE streaming, retries | ✅ Implemented + 9 tests passed |
| 03 | `projects/03-document-rag` — Document RAG Assistant (`doc_rag`) | Chunking, embeddings, SQLite vectors, tenant isolation | ✅ Implemented + 51 tests passed |
| 04 | `projects/04-production-rag` — Production-Ready Hybrid RAG (`prod_rag`) | BM25 + dense + RRF, rerank, MMR, LRU/TTL cache, eval | ✅ Implemented + 8 tests passed |
| 05 | `projects/05-langchain-application` — LangChain 1.x App (`atlas_langchain`) | `create_agent`, `@tool` Literal validation, LCEL, callbacks | ✅ Implemented + 6 tests passed |
| 06 | `projects/06-langgraph-agent` — LangGraph Research Agent (`atlas_langgraph`) | `StateGraph`, reducers, retry/fallback, checkpoints, HITL `interrupt()` | ✅ Implemented + 4 tests passed |
| 07 | `projects/07-mcp-server` — MCP 2.x Server & Client (`atlas_mcp`) | `MCPServer`, `Client`, path sandbox, read-only SQL, admin token | ✅ Implemented + 3 tests passed |
| 08 | `projects/08-ai-engineering-capstone` — AI Knowledge Assistant (`atlas_capstone`) | FastAPI, auth, rate-limit, Hybrid RAG, LangGraph, MCP, Docker | ✅ Implemented + 3 tests passed |

## Quick start (koi bhi project run karne ke liye)

=== "Windows PowerShell"

    ```powershell
    cd projects\04-production-rag   # ya 01..08 me se koi bhi project folder
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest
    ```

=== "Linux / Bash"

    ```bash
    cd projects/04-production-rag   # ya 01..08 me se koi bhi project folder
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    ```

## Har project ka standard checklist

- [x] Clear structure (`src/` + `tests/`) + `README.md` (Mermaid architecture diagram ke saath)
- [x] `.env.example` (no real secrets) + `.gitignore` (where env/DB used)
- [x] Windows PowerShell + Linux Bash commands dono
- [x] Sample input + expected output documented
- [x] Automated `pytest` suite (mocked, CI-safe, executed)
- [x] Troubleshooting + security notes + improvement ideas
- [x] Offline mock mode (`ATLAS_MOCK=1`) + NVIDIA real-mode config (`ATLAS_MOCK=0`)

## Learning loop for each project

1. Project ka `README.md` + architecture diagram padho
2. `pytest` chalakar sab green verify karo
3. Mock mode (`ATLAS_MOCK=1`) me CLI / FastAPI server run karo
4. Apna ek feature ya test extend karo — phir GitHub portfolio par push karo
