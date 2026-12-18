---
title: AI Engineer Tools & Stack
description: Practical toolkit map for Python, FastAPI, databases, LLM inference, orchestration, and testing.
date: 2026-12-18
tags:
  - garden
  - tools
---

# 🛠️ AI Engineer Tools & Stack

| Layer | Recommended Default | Why |
|---|---|---|
| **Language & Runtime** | Python 3.12 + `venv` / `uv` | Ecosystem standard for AI, FastAPI, ML |
| **Validation & Contracts** | Pydantic v2 + `mypy`/type hints | Strict request/response & structured LLM outputs |
| **Backend API** | FastAPI + Uvicorn + `httpx` | Native async, SSE streaming, OpenAPI docs |
| **Database & Vectors** | SQLite (local/prototyping) → PostgreSQL + `pgvector` + Redis | Relational integrity + HNSW vectors + caching/rate limits |
| **Hosted & Local Inference** | NVIDIA NIM (`integrate.api.nvidia.com/v1`) / Ollama / vLLM | OpenAI-compatible interface, zero vendor lock-in |
| **Orchestration & Tools** | LangChain `1.x` / LangGraph `1.x` / MCP `2.x` | Stateful graphs, checkpoints, standardized tool servers |
| **Testing & Quality** | `pytest` + mocked LLM transports + offline golden eval sets | Fast CI without burning paid API tokens |
