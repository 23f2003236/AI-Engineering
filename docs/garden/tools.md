---
title: AI Engineer Tools & Stack
description: Practical AI Engineering toolkit with clear reasons why each default is chosen and honest production alternatives.
date: 2026-12-18
tags:
  - garden
  - tools
---

# 🛠️ AI Engineer Tools & Stack (Why + Honest Alternatives)

Har month naye AI frameworks launch hote hain — par production teams boring, observable, testable defaults chunti hain. Neeche wahi stack hai jo is Atlas ke 8 projects powers karta hai, along with **Why I use it** aur **When to switch to an Alternative**.

## Core Engineering Stack Comparison

| Layer | Default Choice in Atlas | Why I Use It | Best Alternative & When to Switch |
|---|---|---|---|
| **Python Packaging** | Python 3.12 + `venv` / `uv` + `pyproject.toml` | Zero-ambiguity dependency locking (`uv` Rust resolver 10-50x faster than pip), native PEP 621 `pyproject.toml` standard. | **Poetry** (agar team pehle se Poetry lockfiles par standardized ho) ya bare `pip + requirements.txt` for ultra-minimal Docker images. |
| **API & Validation** | FastAPI + Uvicorn + Pydantic v2 | Native `asyncio`, automatic OpenAPI docs, `StreamingResponse` SSE streaming, aur Rust-speed Pydantic validation. | **Litestar** (heavy class-based DI teams ke liye) ya **Django Ninja** (agar tumhara auth/ORM ecosystem pehle se Django par hai). |
| **HTTP Client** | `httpx` (AsyncClient) | Ek hi library me sync + async clients, strict connect/read timeouts, aur `MockTransport` for offline unit tests. | **`aiohttp`** (high-concurrency WebSocket/HTTP scraping pipelines ke liye). |
| **Relational & Vector DB** | SQLite (dev) → PostgreSQL 16 + `pgvector` + Redis | Relational metadata, ACL permissions, transactions aur HNSW vector search **ek hi Postgres database** me — zero sync drift! Redis sub-ms rate limits + TTL cache deta hai. | **Qdrant / Milvus** jab vectors 50M+ exceed karein aur dedicated sharded ANN cluster chahiye; **Chroma** fast notebook prototypes ke liye. |
| **Hosted & Local Inference** | NVIDIA NIM (`integrate.api.nvidia.com/v1`) / Ollama / vLLM | OpenAI-compatible HTTP contract (`NVIDIA_BASE_URL`), isliye provider swap sirf config change hai — code zero change. | **OpenAI / Anthropic SDKs** native prompt caching ya computer-use APIs ke liye; **llama.cpp** pure CPU/edge GGUF inference ke liye. |
| **Workflow & Agent Layer** | Plain Python + LangChain 1.x / LangGraph 1.x | Deterministic workflows ke liye plain Python classes best hain; jab branching cycles, checkpoints aur `interrupt()` HITL chahiye tab LangGraph clean hai. | **LlamaIndex Workflows** (document-heavy ETL pipelines ke liye) ya **PydanticAI** (ultra-lightweight typed agents ke liye). |
| **Tool Protocol** | MCP Python SDK `2.x` (`MCPServer`) | Standard USB-C jaisa protocol jo tools/resources ko har compatible client (Claude, IDEs, custom agents) ke saath reuse hone deta hai. | **Plain OpenAPI JSON / FastAPI tools** jab sirf ek internal app ke 2-3 private functions expose karne hon. |
| **Testing & Eval** | `pytest` + `pytest-cov` + golden JSONL datasets | Sub-second mocked unit tests CI me without burning API credits, plus golden-set recall/MRR gates regressions catch karne ke liye. | **Promptfoo / Ragas / DeepEval** jab non-engineering PMs ko visual eval dashboards aur matrix comparisons chahiye. |
| **Docs & Knowledge Base** | MkDocs Material + static build (`mkdocs build --strict`) | Git-versioned Markdown, zero server cost on GitHub Pages, offline search index, MathJax, Mermaid aur fast CI checks. | **Docusaurus** (React-heavy custom interactive components aur multi-version API docs ke liye). |

## Decision Rule: Plain Code vs Framework

```text
Simple single prompt -> plain httpx + Pydantic (no framework!)
Multi-step DAG (no loops) -> typed Python functions / async pipeline
Cyclic tool agent + resume after crash + human approval -> LangGraph StateGraph
Shared org-wide tool connectors across apps -> MCP 2.x Server
```

Har extra abstraction debugging latency aur dependency risk add karta hai. Pehle minimal verified primitives use karo, framework sirf tab laao jab state persistence, retries, ya standardized interoperability genuinely zaroori ho.
