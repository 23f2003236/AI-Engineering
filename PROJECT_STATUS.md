# PROJECT STATUS

**Last updated:** 2026-12-18 (Continuation Session — Projects 03–08, System Designs III, SVGs, Quizzes, 404 & Strict Build)
**Live URL:** https://23f2003236.github.io/AI-Engineering/ (GitHub Actions Run #2 verified green 2026-12-18)

## ✅ Completed work

### Phases 0–3 — Foundation & Complete Curriculum (77 Markdown pages)
- **Complete 19-part syllabus** under `docs/` covering CS Foundations, Python, Math/ML, DBMS & SQL (51/51 executed exercises in `sql-exercises.md`), Deep Learning/Transformers, GenAI (incl. `multimodal-and-routing.md`), NVIDIA NIM, FastAPI, RAG (6 deep pages), LangChain 1.7.0, LangGraph 1.3.4, MCP 2.3.0 (`MCPServer`), Agentic AI, Production AI/LLMOps, DevOps, DSA (`complexity-and-patterns.md`, `core-data-structures.md`, `advanced-patterns.md`, `practice-problems.md`), AI System Design (`ai-system-designs.md` Designs 1–2, `ai-system-designs-2.md` Designs 3–6, `ai-system-designs-3.md` Designs 7–12), Projects, and Interview Prep.
- **Blue Book UI & Theme Experience:** Collapsible left sidebar (`>` chevrons like Blue Book), 4 selectable reading themes (**Dark Black**, **Blue Book Slate**, **Midnight Emerald**, **Daylight Light**), and subtle toggleable background snowfall (`#atlas-snow`).
- **Visuals:** 50+ Mermaid diagrams + **3 original SVG illustrations** (`docs/assets/diagrams/tokenization-embeddings.svg`, `self-attention-qkv.svg`, `rag-hybrid-pipeline.svg`).
- **404 Page:** `overrides/404.html` configured in `mkdocs.yml` (`custom_dir: overrides`).

### Phase 4 — Interactive Learning
- Embedded working `.atlas-quiz` blocks (localStorage-backed) in **19 chapters** spanning CS, Python, Math, ML, SQL, Transformers, GenAI, NVIDIA, FastAPI, RAG, LangChain, LangGraph, MCP, Agents, Production AI, DevOps, DSA, and System Design.
- Chapter completion button + Progress Dashboard (`docs/progress.md`, updated to include `multimodal-and-routing`, `dsa/advanced-patterns`, `ai-system-designs-2`, and `ai-system-designs-3`).

### Phase 5 — All 8 Industry Projects Implemented & Verified (103/103 pytest passed)
1. `projects/01-python-foundations` (`atlas_textkit`) — **19 passed**
2. `projects/02-fastapi-nvidia-llm` (FastAPI NVIDIA Gateway) — **9 passed**
3. `projects/03-document-rag` (`doc_rag`) — **51 passed**
4. `projects/04-production-rag` (`prod_rag`) — fixed `api.py` dependency scoping bug, calibrated `min_relevance=0.35`, added `tests/` + `README.md` — **8 passed**
5. `projects/05-langchain-application` (`atlas_langchain`, LangChain 1.7.0 `create_agent`, `@tool` Literal args, `DeterministicAtlasChatModel`, `TicketTriage` structured output, `AtlasTraceCallback`) — **6 passed**
6. `projects/06-langgraph-agent` (`atlas_langgraph`, LangGraph 1.3.4 `StateGraph`, reducers, retry/fallback recovery, `InMemorySaver` checkpoints, `interrupt()` HITL approval/revision loop) — **4 passed**
7. `projects/07-mcp-server` (`atlas_mcp`, MCP 2.3.0 `MCPServer` + `Client`, workspace path sandboxing, read-only SQL guard, constant-time admin token verification) — **3 passed**
8. `projects/08-ai-engineering-capstone` (`atlas_capstone`, FastAPI + API-key auth + tenant isolation + rate limiting + Hybrid RAG + LangGraph + MCP tool calls + offline eval + `/v1/metrics` + `Dockerfile` + `docker-compose.yml`) — **3 passed**

### Phase 6 — Quality & Verification
- `mkdocs build --strict` → **0 warnings, 0 errors** (77 Markdown pages, built cleanly).
- Live NVIDIA API (`https://integrate.api.nvidia.com/v1`) verified via env-only key (`nvidia/nemotron-3.5-bolt-e4b` chat 200 OK, `nvidia/nemotron-3.5-embed-1b` embed 200 OK; Project 02 & Project 08 live calls 200 OK). Key never committed.
- `docs/mcp/mcp-fundamentals.md` updated & verified against installed `mcp==2.3.0` (`MCPServer` & `Client`).
- All `pyproject.toml` files configured with `pythonpath = ["src"]` so `pytest` runs cleanly.

## ⚠️ Honest limitations / user-side actions remaining

1. **GitHub Pages toggle:** Once pushed to `https://github.com/23f2003236/AI-Engineering`, ensure repo **Settings → Pages → Source = GitHub Actions** is enabled so `.github/workflows/deploy.yml` publishes `https://23f2003236.github.io/AI-Engineering/`.
2. **Docker Compose execution:** `Dockerfile` and `docker-compose.yml` are provided in `projects/08-ai-engineering-capstone/` for server/cloud deployment, not built locally (user intentionally skips Docker Desktop to save disk space).

## 🎯 Exact next steps for the user

1. Initialize Git, set your GitHub repo remote, uncomment `repo_url` / `repo_name` in `mkdocs.yml`, push to `main`, and enable GitHub Pages (`Source = GitHub Actions`).
2. Test `ATLAS_MOCK=0` locally with your own `NVIDIA_API_KEY` from `https://build.nvidia.com/`.
