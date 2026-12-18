---
title: Resume & Portfolio Templates
description: Single-column ATS resume template (Markdown + .docx download), 10 before/after bullet rewrites, GitHub profile README template, portfolio checklist, and how to present Projects 01-08.
tags: [career, interview, projects]
status: evergreen
difficulty: beginner
---

# ATS-Friendly AI Engineer Resume & Portfolio Guide

Recruiters initial screen me sirf **6–10 seconds** lagate hain, aur usse pehle ATS parser formatting decode karta hai. Fancy two-column Canva PDFs, progress-bar skill ratings (`Python ████░ 80%`), aur buzzword-stuffed summaries parsing break karte hain aur senior reviewers ko turant fake lagte hain.

**Downloadable Template:** [Download ATS-Friendly Resume Template (.docx)](../assets/downloads/ai-engineer-ats-resume-template.docx) — single-column, zero text boxes, standard headings taaki har ATS (`Greenhouse`, `Lever`, `Workday`, `Ashby`) 100% text parse kare.

---

## 1. Copy-Paste ATS Resume Template (Markdown / 1-Page)

```markdown
# YOUR FULL NAME
City, India | +91-XXXXXXXXXX | email@domain.com | github.com/handle | linkedin.com/in/handle

## SUMMARY
AI / Backend Engineer building tested Python, FastAPI, Hybrid RAG, LangGraph, and MCP systems.
Focused on retrieval evaluation harnesses, multi-tenant API security, and reproducible deployments.

## TECHNICAL SKILLS
- Languages & Backend: Python 3.12, SQL (SQLite/PostgreSQL), FastAPI, Pydantic v2, AsyncIO, httpx, Pytest
- AI, RAG & Orchestration: Hybrid BM25 + Dense RRF, MMR, LangChain 1.x, LangGraph 1.x, MCP 2.x, NVIDIA NIM
- Infra & Reliability: Docker, GitHub Actions CI, Pytest Coverage Gates, Structured JSON Logging, Rate Limiting

## PROJECTS
### Multi-Tenant AI Knowledge Assistant (FastAPI, Hybrid RAG, LangGraph, MCP 2.x) | GitHub
- Implemented constant-time X-API-Key authentication, per-tenant sliding-window 429 rate limiting, and X-Request-ID latency logging.
- Built tenant-isolated SQLite Hybrid RAG (Okapi BM25 + dense vectors + RRF k=60) with tenant-prefixed cache invalidation.
- Orchestrated retrieval, embedded MCP tool execution, and low-relevance refusal gates in LangGraph with offline /v1/eval checks.

### Production Hybrid RAG & Evaluation Harness (Python, FastAPI, SQLite) | GitHub
- Engineered SHA-256 incremental snapshot sync to skip re-embedding unchanged documents during re-ingestion.
- Combined Okapi BM25, dense cosine retrieval, RRF fusion, lexical reranking, and MMR diversity behind FastAPI REST routes.
- Built a deterministic golden-set eval suite tracking hit@k, MRR, nDCG, term coverage, and unanswerable refusal consistency.

### Stateful LangGraph Research Agent & Hardened MCP Server (Python, LangGraph, MCP 2.x) | GitHub
- Designed cyclic agent workflows with InMemorySaver checkpoints, retry-exhaustion fallback routing, and interrupt() HITL approvals.
- Hardened an MCP server with Path.resolve().relative_to() workspace sandboxing, read-only SQL guards, and hmac.compare_digest scopes.

## EXPERIENCE / OPEN SOURCE / INTERNSHIPS
### Software / AI Engineering Intern — Company Name | Month YYYY – Month YYYY
- [Action Verb] + [Specific System / API / Eval You Built] + [Truthful Measured / Verified Outcome]

## EDUCATION
B.Tech / B.E. in Computer Science (or Degree) — University Name | YYYY – YYYY | CGPA: X.X/10
```

---

## 2. 10 Before -> After Bullet Rewrites (No Fake Metrics)

**Formula:** `[Strong Action Verb] + [Exact System, Mechanism & Tech] + [Verifiable Test, Security, or Eval Outcome]`

| # | Weak "Before" Bullet | Strong Truthful "After" Bullet |
|---|---|---|
| 1 | *"Built an AI chatbot using ChatGPT API and Python."* | *"Built a streaming FastAPI LLM gateway supporting SSE backpressure, timeout/retry limits, and mock-vs-live dependency injection."* |
| 2 | *"Worked on RAG project to search PDFs."* | *"Implemented Hybrid RAG combining Okapi BM25 and dense cosine search via RRF (`k=60`) with MMR redundancy pruning and refusal thresholds."* |
| 3 | *"Used LangChain and LangGraph for agents."* | *"Orchestrated stateful LangGraph workflows with `InMemorySaver` checkpointing, retry-exhaustion fallbacks, and human-in-the-loop `interrupt()` gates."* |
| 4 | *"Created an MCP tool server."* | *"Built a hardened MCP 2.x server enforcing `Path.resolve().relative_to()` sandboxing, null-byte rejection, read-only SQL guards, and constant-time scope checks."* |
| 5 | *"Improved accuracy of AI responses to 95%."* (unverifiable fluff) | *"Built a golden-set RAG evaluation runner measuring `hit@k`, `MRR`, `nDCG`, and refusal consistency on curated unanswerable queries in CI."* |
| 6 | *"Added authentication and security to API."* | *"Enforced `hmac.compare_digest` `X-API-Key` validation, per-tenant sliding-window `429 Retry-After` rate limiting, and cross-tenant data isolation tests."* |
| 7 | *"Knows SQL and databases."* | *"Designed SQLite/WAL ingestion tables with SHA-256 content-hash deduplication to skip redundant embedding calls on unchanged document snapshots."* |
| 8 | *"Reduced latency of RAG application."* | *"Added a TTL-backed tenant-prefixed query cache with automatic namespace invalidation on ingestion, eliminating duplicate LLM roundtrips."* |
| 9 | *"Wrote unit tests for project."* | *"Automated unit, failure-mode, and contract tests in pytest with `>=80%` `src/` coverage gates plus opt-in live API smoke verification."* |
| 10 | *"Deployed Python app on GitHub."* | *"Packaged FastAPI + SQLite workflows with environment-isolated configs (`mock` vs `live` NIM modes), Dockerfiles, and GitHub Actions CI checks."* |

---

## 3. GitHub Profile `README.md` Template

Create a repo matching your GitHub username (`github.com/<username>/<username>`) and keep it crisp:

```markdown
### Hi, I'm <Your Name> — AI & Backend Engineer

I build testable Python, FastAPI, Hybrid RAG, LangGraph, and MCP systems designed to run both offline (deterministic mocks) and online (NVIDIA NIM / OpenAI-compatible inference).

#### Featured Engineering Work
- **Multi-Tenant AI Knowledge Assistant** — FastAPI gateway, tenant-isolated SQLite Hybrid RAG (BM25 + Dense + RRF), LangGraph orchestration, MCP 2.x tools, and `/v1/eval`.
- **Production Hybrid RAG Engine** — Incremental SHA-256 ingestion, MMR reranking, TTL cache, and golden-set retrieval evaluation.
- **Hardened MCP Server & Stateful Agent** — Path/SQL sandboxing, checkpoint recovery, HITL interrupts, and coverage-gated test suites.

#### Core Stack
`Python 3.12` · `FastAPI` · `SQLite / PostgreSQL` · `Hybrid RAG (BM25 + RRF)` · `LangGraph` · `MCP 2.x` · `Pytest` · `Docker`
```

---

## 4. 12-Point GitHub Portfolio Checklist

Before pasting any repo link on your resume, verify every single box:

1. **Zero secrets in git history:** `.env` gitignored, `.env.example` committed with placeholders only.
2. **Offline quickstart works:** Clone -> `pip install` -> run tests works **without** paid API keys.
3. **Mermaid architecture diagram** at top of `README.md` showing components, data flow, and failure gates.
4. **Clear failure handling documented:** 429 retries, circuit/fallback, refusal gates, path sandboxing.
5. **Typed Python & Pydantic models:** No untyped nested dicts passed across service boundaries.
6. **Passing CI badge:** GitHub Actions runs `pytest --cov` cleanly on push/PR.
7. **Pinned / bounded dependencies:** `pyproject.toml` aur lock/pins avoid random breakage.
8. **Concrete curl / CLI examples:** Copy-paste commands with expected JSON output sample.
9. **Eval or benchmark evidence:** Even a 15-query curated test set in repo beats "feels good" claims.
10. **Clean commit history:** Descriptive commits (`feat:`, `fix:`, `test:`), no `final-final-v3`.
11. **Zero dead boilerplate:** Remove unused starter files, broken screenshots, or `YOUR_USERNAME` leftovers.
12. **2-minute spoken defense ready:** Har architecture choice par *"why this over X?"* answer crisp ho.

---

## 5. How to Present All 8 Atlas Projects in Interviews

Resume par **sirf best 3 projects** rakho (usually `08`, `04`, aur `06` or `07`), aur baaki foundational projects (`01`, `02`, `03`, `05`) ko interview depth aur coding prep ke liye use karo:

| Project | Role on Resume vs Interview | Killer Line to Say | What Interviewers Probe | Link |
|---|---|---|---|---|
| **01 — Python Foundations** | Coding fluency base (not a standalone resume bullet) | *"Built typed CLI + retry/async utilities with full unit coverage before touching frameworks."* | `asyncio` event loop, immutable dataclasses, retry backoff | [Project 01](../projects/01-python-toolkit.md) |
| **02 — NVIDIA NIM Gateway** | Strong early backend proof (Fresher/Backend roles) | *"Built a streaming SSE proxy with explicit empty-choice chunk handling and request-ID tracing."* | SSE framing, timeout vs retry, HTTPX pooling | [Project 02](../projects/02-nvidia-gateway.md) |
| **03 — Document RAG** | Learning milestone (shows fundamentals from scratch) | *"Implemented cosine retrieval & citation grounding from scratch before adopting hybrid fusion."* | Chunk overlap trade-offs, embedding normalization | [Project 03](../projects/03-document-rag.md) |
| **04 — Production RAG** | **Flagship Resume Project #2** | *"Added SHA-256 incremental ingest, BM25+Dense RRF, MMR diversity, and a golden-set eval harness."* | RRF formula `1/(k+r)`, why MMR, unanswerable refusal | [Project 04](../projects/04-production-rag.md) |
| **05 — LangChain App** | Framework fluency (LCEL, structured output) | *"Used LCEL + Pydantic structured parsing with deterministic mock runnables for CI parity."* | LCEL vs raw SDK, parser failure fallback | [Project 05](../projects/05-langchain-app.md) |
| **06 — LangGraph Agent** | **Flagship Resume Project #3 (pair with 07)** | *"Built stateful cyclic research loops with `InMemorySaver` checkpoints and HITL `interrupt()`."* | Graph loops vs DAGs, state recovery on crash | [Project 06](../projects/06-langgraph-agent.md) |
| **07 — Hardened MCP Server** | **Security Differentiator** | *"Hardened MCP 2.x filesystem & SQLite tools against path traversal, null bytes, and stacked SQL."* | `relative_to()` bypass tricks, `hmac.compare_digest` | [Project 07](../projects/07-mcp-server.md) |
| **08 — AI Engineering Capstone** | **Flagship Resume Project #1 (Lead with this)** | *"Unified multi-tenant auth, sliding-window rate limits, hybrid RAG, LangGraph, MCP tools, and `/v1/eval`."* | Tenant isolation in DB+cache, 429 burst logic, E2E latency | [Project 08](../projects/08-ai-capstone.md) |
