---
title: Project 08 — AI Engineering Capstone
tags: [projects, capstone, production]
status: evergreen
difficulty: advanced
---

# 🛠️ Project 08 Walkthrough — Multi-Tenant AI Engineering Capstone

**Folder:** `projects/08-ai-engineering-capstone/` · **Tests:** `3 passed` (+ live NVIDIA NIM verified 2026-12-18)

## Architecture & File Tour
- `src/atlas_capstone/security.py` — constant-time `ApiKeyAuthenticator`, `SlidingWindowRateLimiter` (`429`), `ServiceMetrics`.
- `src/atlas_capstone/rag.py` — tenant-isolated SQLite Hybrid RAG (`BM25` + dense hashing + RRF) + per-tenant answer cache.
- `src/atlas_capstone/mcp_tools.py` + `workflow.py` — LangGraph `StateGraph` calling `MCPServer` tools (`lookup_runbook`, `kb_stats`) when needed!
- `src/atlas_capstone/api.py` — FastAPI gateway (`/healthz`, `/v1/ingest`, `/v1/ask`, `/v1/eval`, `/v1/metrics`, `X-Request-ID` middleware).
- `Dockerfile` & `docker-compose.yml` — containerized API + PostgreSQL + Redis production blueprint.

## Hugging Face Spaces / Cloud Demo Wrapper
Local `ATLAS_MOCK=1` mode ke saath Gradio UI mount karke HF Spaces par interactive multi-tenant demo run kar sakte ho (`uvicorn` ya `gr.mount_gradio_app(app, demo, path="/ui")`).

## Copyable Resume Bullet
- *Engineered a multi-tenant AI Knowledge Assistant integrating FastAPI, API-key auth, sliding-window rate limiting (`429`), tenant-isolated Hybrid RAG (BM25 + dense RRF), LangGraph orchestration with embedded MCP 2.x tools, and automated `/v1/eval` regression checks.*

## Interview Q&A
**Q1. Tenant A ka cached answer Tenant B ko leak na ho iske liye Capstone me kya guard hai?**
*Answer:* Cache keys mandatory `tenant_id:` prefix use karti hain, SQL queries verified API key ke `tenant_id` par filter hoti hain, aur document ingest usi tenant ka cache invalidate karta hai.

**Related:** [Projects Catalog](index.md) · [AI System Designs III](../system-design/ai-system-designs-3.md) · [Cloud Deployment](../devops/cloud-deployment-hands-on.md)
