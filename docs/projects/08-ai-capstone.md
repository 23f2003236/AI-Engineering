---
title: Project 08 — AI Engineering Capstone
description: End-to-end walkthrough of atlas_capstone — multi-tenant FastAPI gateway, constant-time X-API-Key auth, sliding-window 429 rate limiter, SQLite Hybrid RAG, LangGraph + MCP 2.x orchestration, offline eval, and Docker blueprint.
tags: [projects, capstone, production]
status: evergreen
difficulty: advanced
colab: notebooks/09_rag_evaluation.ipynb
---

# 🛠️ Project 08 Walkthrough — Multi-Tenant AI Engineering Capstone

**Folder:** [`projects/08-ai-engineering-capstone/`](https://github.com/23f2003236/AI-Engineering/tree/main/projects/08-ai-engineering-capstone) · **Companion Notebook:** [Open in Colab](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/09_rag_evaluation.ipynb) ([Source](https://github.com/23f2003236/AI-Engineering/blob/main/notebooks/09_rag_evaluation.ipynb))

## 1. Problem & Business Value

Alag-alag tutorials me FastAPI, RAG, LangGraph, aur MCP alag pieces me dikhte hain — lekin real AI Engineer job me tumhe **ek unified multi-tenant service** ship karni hoti hai jahan authentication, rate limiting, tenant data isolation, hybrid search, tool orchestration, observability metrics, evaluation gates, aur containerization saath kaam karein.

Project 08 (`atlas_capstone`) poori **AI Engineering Atlas** curriculum ko ek cohesive production-shaped codebase me jodta hai:
1. **Security First:** Constant-time `X-API-Key` → `tenant_id` mapping (client kabhi khud `tenant_id` spoof nahi kar sakta) + per-tenant sliding-window `429` rate limiting.
2. **Tenant-Isolated Hybrid RAG:** Per-tenant SQLite BM25 + dense hashing vectors + RRF fusion + `tenant_id:` prefixed LRU/TTL cache.
3. **LangGraph + MCP 2.x Tooling:** `StateGraph` retrieval relevance check karta hai, runbook/stats queries par embedded `MCPServer` tools call karta hai, aur weak relevance par safely refuse karta hai.

## 2. Architecture Diagram

```mermaid
flowchart LR
    Client["Client + X-API-Key"] --> MW["HTTP Middleware<br/>(X-Request-ID + Latency)"]
    MW --> Auth["ApiKeyAuthenticator<br/>(401) + RateLimiter (429)"]
    Auth --> Cache["Tenant Answer Cache<br/>(tenant_id:question)"]
    Cache -->|"hit"| Out["Cached JSON Response"]
    Cache -->|"miss"| Graph["LangGraph CapstoneState"]
    Graph --> Ret["retrieve_node<br/>TenantRAGStore (BM25 + Dense RRF)"]
    Ret -->|"runbook / stats"| MCP["mcp_node<br/>MCPServer (lookup_runbook, kb_stats)"]
    Ret -->|"low_relevance"| Refuse["refuse_node (grounded=false)"]
    Ret -->|"confident"| Gen["generate_node"]
    MCP --> Gen
    Gen --> LLM["MockLLM | NvidiaChatLLM"]
    LLM --> Cache
    LLM --> Out
```

## 3. Tech Choices & Why

| Decision | Choice Made | Why Not Alternatives? |
|---|---|---|
| **Tenant Identity** | Derived strictly from `ApiKeyAuthenticator` (`X-API-Key`) | Request JSON body me `tenant_id` accept karna IDOR vulnerability khol deta hai; server-side API key mapping unspoofable hai. |
| **Workflow Control** | LangGraph `StateGraph` calling embedded `MCPServer` | Fixed retrieve → optional MCP tool → generate/refuse routing clear graph audit trail (`steps[]`) aur deterministic refusal deta hai. |
| **Rate Limiter** | `SlidingWindowRateLimiter` (`collections.deque` + `threading.Lock`) | Fixed-window counters boundary burst (2× limit) allow karte hain; sliding window true per-minute SLA enforce karta hai (Redis ZSET equivalent). |
| **Deployment Ready** | Multi-stage `Dockerfile` + `docker-compose.yml` (`postgres`, `redis`) | Local SQLite/mock run seconds me hota hai, jabki Compose blueprint multi-worker Postgres/Redis path dikhata hai. |

## 4. Folder Tour

- [`pyproject.toml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/08-ai-engineering-capstone/pyproject.toml), [`Dockerfile`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/08-ai-engineering-capstone/Dockerfile), [`docker-compose.yml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/08-ai-engineering-capstone/docker-compose.yml).
- `src/atlas_capstone/config.py` — env-driven `Settings` (`ATLAS_API_KEYS`, `ATLAS_RATE_LIMIT_PER_MIN`, `ATLAS_MIN_RELEVANCE`, NVIDIA config).
- `src/atlas_capstone/security.py` — `ApiKeyAuthenticator`, `SlidingWindowRateLimiter`, `ServiceMetrics`.
- `src/atlas_capstone/rag.py` — `TenantRAGStore` (SQLite chunks, blake2b dense + Okapi BM25 + RRF, tenant cache invalidation).
- `src/atlas_capstone/mcp_tools.py` — embedded `MCPServer` (`kb_stats`, `lookup_runbook`) + async/sync `Client` bridge.
- `src/atlas_capstone/workflow.py` — LangGraph `StateGraph` (`retrieve` → `mcp_tool` / `generate` / `refuse`).
- `src/atlas_capstone/llm.py` — `MockLLM` + `NvidiaChatLLM` (with bounded 3-attempt exponential retry).
- `src/atlas_capstone/eval.py` — `evaluate_assistant()` measuring `pass_rate` and `refusal_accuracy`.
- `src/atlas_capstone/api.py` & `cli.py` — FastAPI app (`/healthz`, `/v1/metrics`, `/v1/ingest`, `/v1/ask`, `/v1/eval`) + `X-Request-ID` middleware.

## 5. Step-by-Step Build with Real Code

### Step 1: Constant-Time Auth & Sliding-Window Rate Limiting
`_get_auth_ctx` pehle `ApiKeyAuthenticator.authenticate()` aur phir `SlidingWindowRateLimiter.check()` chalata hai — fail par `401` ya `429` return hota hai before any RAG/LLM compute kharch ho:

```python
--8<-- "projects/08-ai-engineering-capstone/src/atlas_capstone/security.py:25:62"
```

### Step 2: Tenant-Isolated Cache & Hybrid Search
`TenantRAGStore` har SQL query `WHERE tenant_id = ?` se scope karta hai aur `ingest()` par sirf usi tenant ke cache keys `_invalidate_tenant_cache(tenant_id)` se drop karta hai:

```python
--8<-- "projects/08-ai-engineering-capstone/src/atlas_capstone/rag.py:91:145"
```

### Step 3: LangGraph Orchestration Calling MCP 2.x Tools
`build_capstone_graph` conditional routing me decide karta hai ki runbook/stats query ke liye `MCPServer` tool invoke karna hai, ya `top_relevance < min_relevance` par `refuse_node` par jaana hai:

```python
--8<-- "projects/08-ai-engineering-capstone/src/atlas_capstone/workflow.py:42:80"
```

### Step 4: FastAPI Gateway with `X-Request-ID` Middleware
Notice `AuthDep = Annotated[AuthContext, Depends(_get_auth_ctx)]` module scope par defined hai aur middleware har request latency `ServiceMetrics` me record karke `X-Request-ID` header inject karta hai:

```python
--8<-- "projects/08-ai-engineering-capstone/src/atlas_capstone/api.py:51:110"
```

## 6. How to Run (Mock, Live & Docker Compose)

=== "Windows PowerShell (Mock + Live)"
    ```powershell
    cd projects\08-ai-engineering-capstone
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    $env:PYTHONPATH = "src"; $env:ATLAS_MOCK = "1"
    python -m atlas_capstone demo
    uvicorn atlas_capstone.api:create_app --factory --port 8000

    # Test tenant isolation & MCP tool route:
    curl.exe -s -X POST http://127.0.0.1:8000/v1/ask -H "X-API-Key: dev-tenant-a" -H "Content-Type: application/json" -d "{\"question\":\"What does the outage runbook say?\"}"

    # 2) Live NVIDIA NIM Mode
    $env:ATLAS_MOCK = "0"
    $env:NVIDIA_API_KEY = "nvapi-..."
    $env:NVIDIA_MODEL = "nvidia/nemotron-3.5-bolt-e4b"
    uvicorn atlas_capstone.api:create_app --factory --port 8000
    ```

=== "Linux / Bash (Mock, Live & Docker)"
    ```bash
    cd projects/08-ai-engineering-capstone
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_capstone demo
    PYTHONPATH=src ATLAS_MOCK=1 uvicorn atlas_capstone.api:create_app --factory --port 8000

    # 2) Live NVIDIA NIM Mode
    PYTHONPATH=src ATLAS_MOCK=0 NVIDIA_API_KEY="nvapi-..." \
      NVIDIA_MODEL="nvidia/nemotron-3.5-bolt-e4b" \
      uvicorn atlas_capstone.api:create_app --factory --port 8000

    # 3) Server / CI Docker Compose (API + Postgres + Redis)
    docker compose up --build
    ```

### Demo Screenshot / Recording Placeholder

```bash
asciinema rec p08-capstone-demo.cast -c "python -m atlas_capstone demo"
# Convert to GIF: agg p08-capstone-demo.cast docs/assets/p08-demo.gif
```

## 7. Test Evidence

Actual `pytest` output on `projects/08-ai-engineering-capstone`:

```text
$ pytest -c projects/08-ai-engineering-capstone/pyproject.toml projects/08-ai-engineering-capstone/tests --cov=atlas_capstone -ra --no-header
......................s                                                  [100%]
TOTAL                                                                   572     17    97%
Required test coverage of 80% reached. Total coverage: 97.03%
22 passed, 1 skipped in 5.57s
```

*(Note: 1 `@pytest.mark.live` smoke test skips unless `NVIDIA_API_KEY` is set; live capstone multi-tenant NIM call verified on 2026-12-18.)*

Tests verify `401` auth rejection, strict Tenant A vs Tenant B isolation (Tenant B cannot retrieve or hit Tenant A's cached answers), `mcp_tool` execution inside LangGraph, `/v1/eval` pass & refusal rates, `429` rate limiting, `X-Request-ID`, and live-mode placeholder config guards. (Live NVIDIA NIM smoke calls were also verified on 2026-12-18 via env-only key.)

## 8. Failure Modes & Defensive Handling

1. **Missing/invalid API key:** `401 Unauthorized` before touching cache, SQLite, or LLM.
2. **Traffic spike / noisy neighbor:** Per-tenant `SlidingWindowRateLimiter` returns `429` for Tenant A without starving Tenant B's quota!
3. **Cross-tenant data or cache leak:** SQLite `WHERE tenant_id = ?`, `tenant_id:` cache prefix, aur per-tenant cache invalidation ensure zero bleed.
4. **Low relevance / out-of-scope query:** `route_after_retrieve` routes to `refuse_node` (`grounded=false`), incrementing `metrics.refusals` without hallucinating.
5. **Async event loop conflict:** Sync FastAPI route `def ask` runs inside AnyIO threadpool so `asyncio.run(call_mcp_tool(...))` in `mcp_tools.py` safely creates its own loop without `"cannot run while another loop is running"`.

## 9. What Changes at 100x Scale

- **Database & Vector Index:** Swap SQLite `chunks` table for **PostgreSQL + `pgvector` HNSW** with `tenant_id` partitioning or Row-Level Security (RLS).
- **Distributed Rate Limiter & Cache:** Move `SlidingWindowRateLimiter` and `self._cache` from process RAM into **Redis** (`ZSET` Lua script + versioned keys) across horizontally scaled pods.
- **Persistent MCP Pool:** Instead of spinning up an in-memory `Client(server)` on each call, maintain a persistent Streamable HTTP MCP client session with healthchecks and circuit breakers.

## 10. Cost & Latency Notes

- **Tenant Cache Hits:** Repeated questions return in `< 1 ms` with zero LLM/embedding spend and increment `metrics.cache_hits`.
- **Selective MCP Invocation:** `mcp_node` sirf tab trigger hota hai jab query operational runbooks/stats maange — normal KB queries unnecessary tool overhead skip karti hain.
- **Bounded Retries:** `NvidiaChatLLM` caps retries at 3 attempts (`0.25s, 0.50s` backoff) preventing infinite hangs on upstream 5xx.

## 11. Interview Questions & Model Answers

**Q1. Tenant A ka cached answer Tenant B ko leak na ho iske liye Capstone me kya guards hain?**
*Answer:* Pehla guard: `tenant_id` sirf constant-time verified `X-API-Key` se derive hota hai, client JSON se nahi. Doosra: SQL retrieval `WHERE tenant_id = ?` filter karta hai. Teesra: in-memory cache keys `f"{tenant_id}:..."` prefix use karti hain, aur document ingest sirf usi tenant ki cached entries purge karta hai.

**Q2. Rate limiting ko `SlidingWindowRateLimiter` se implement karna fixed-window counter se better kyun hai?**
*Answer:* Fixed-window (`00:00–01:00`) me user `00:59` par 60 requests aur `01:01` par 60 more bhej kar 2 seconds me 2× burst maar sakta hai. Sliding window `deque` `now - 60s` cutoff ke saath strict rolling quota enforce karta hai.

**Q3. FastAPI `/v1/ask` route `async def` ke bajaye sync `def` kyun rakha gaya hai?**
*Answer:* Code sync `sqlite3`, sync `httpx.Client`, aur `asyncio.run(call_mcp_tool(...))` use karta hai. FastAPI sync `def` routes ko automatic worker threadpool me chalata hai, jisse main Uvicorn event loop block nahi hota aur nested `asyncio.run()` error bhi nahi aata.

**Q4. LangGraph workflow me `refuse_node` ko explicit graph node banana prompt-only refusal se better kyun hai?**
*Answer:* Prompt-only refusal me kabhi-kabhi LLM ignore karke hallucinate kar deta hai aur full generation tokens kharch hote hain. Explicit `refuse_node` deterministic threshold gate par LLM call hi skip karta hai, `grounded=False` guarantee karta hai, aur `metrics.refusals` telemetry increment karta hai.

**Q5. Single-node SQLite capstone ko Kubernetes/multi-pod production me scale karne ke liye top 3 changes kya honge?**
*Answer:* (1) `TenantRAGStore` ko Postgres + `pgvector` (filtered HNSW + RLS) par migrate karna, (2) in-memory `SlidingWindowRateLimiter` aur answer cache ko centralized Redis cluster me shift karna, aur (3) `Settings.api_keys` env string ki jagah hashed API keys + OAuth/JWT KMS store use karna.

## 12. Truthful Resume Bullets

- *Architected a multi-tenant AI Engineering Capstone integrating FastAPI, constant-time `X-API-Key` authentication, per-tenant sliding-window `429` rate limiting, and `X-Request-ID` latency telemetry.*
- *Built a tenant-isolated Hybrid RAG + LangGraph workflow (`SQLite` BM25 + dense RRF, `tenant_id:` cache invalidation) that dynamically invokes embedded MCP `2.x` tools (`MCPServer` + `Client`) and enforces deterministic refusal gates.*
- *Implemented an offline `/v1/eval` regression suite and multi-stage Docker + Compose blueprint (`API + Postgres + Redis`), verified across end-to-end `pytest` tests and live NVIDIA NIM endpoints.*

## 13. Common Mistakes

- `create_app` me `store.close()` cleanup bhool jaana (`tmp_path` Windows tests me open file handle errors de sakte hain).
- Client request body se `tenant_id` read karna instead of authenticated API key mapping.
- `api.py` me `AuthDep = Annotated[AuthContext, Depends(_get_auth_ctx)]` ko `create_app` ke andar move kar dena (breaks `from __future__ import annotations`).

## 14. Exercises — Extend It Yourself

1. **Gradio UI mount:** `gr.mount_gradio_app(app, demo, path="/ui")` add karke Hugging Face Spaces par clickable multi-tenant demo deploy karo.
2. **SSE Streaming `/v1/ask/stream`:** `workflow.py` ko `graph.stream(..., stream_mode="updates")` par wrap karke real-time LangGraph node progress (`retrieve` → `mcp_tool` → `generate`) stream karo.
3. **Redis-backed limiter:** `SlidingWindowRateLimiter` ko `Protocol` banakar optional Redis ZSET Lua implementation add karo.

## 15. Interactive Quiz

<div class="atlas-quiz" data-title="Project 08 Capstone Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Multi-tenant RAG API me tenant_id kahan se aana chahiye?",
        "options": ["Server-side verified X-API-Key / JWT token se", "Client JSON request body field se", "URL query param ?tenant= se without check"],
        "answer": 0,
        "explain": "Client-supplied tenant_id bina auth check ke IDOR cross-tenant leak kar deta hai."
      },
      {
        "q": "Capstone me `mcp_tool` node kab invoke hota hai?",
        "options": ["Jab query operational runbook ya kb_stats maange", "Har single request par blindly", "Sirf 401 error par"],
        "answer": 0,
        "explain": "route_after_retrieve selective MCP tool calls route karta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Projects Catalog](index.md) · [AI System Designs III](../system-design/ai-system-designs-3.md) · [Cloud Deployment](../devops/cloud-deployment-hands-on.md)
