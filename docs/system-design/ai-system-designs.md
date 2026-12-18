---
title: AI System Designs
---

# AI System Designs — Full Worked Designs (Interview-Ready)

## 1. Introduction

Yeh chapter AI Engineering ke signature design questions ko **fully worked** karta hai —
requirements, estimates, architecture, data models, APIs, bottlenecks, tradeoffs. Do deep
dives: **(A) ChatGPT-style streaming chat application** aur **(B) Scalable enterprise RAG
system**. Baaki designs (ingestion pipeline, agent platform, inference gateway) ka condensed
blueprint bhi included hai — har design me mermaid diagram + component explanations
("diagram ke bina explanation nahi" rule).

## 2. Design A — ChatGPT-style streaming chat application

### 2.1 Requirements & assumptions

- **Functional:** multi-turn chat, streaming responses, conversation history, feedback
  (👍/👎), model selection (cheap/premium), moderation.
- **Non-functional:** 1M DAU, p95 first-token < 1.5s, p95 full-answer < 8s, availability
  99.9%, cost budget per DAU, tenant isolation.

### 2.2 Capacity estimation

```text
10M chats/day ÷ 86400 ≈ 116 QPS avg, ×4 peak ≈ 460 QPS
Tokens: 2k avg/chat → 20B tokens/day
  → token throughput ≈ 230k tokens/sec average (peak ~1M/sec)
Cost (illustrative $0.15/$0.60 per 1M in/out): ≈ $7.5k/day → routing/caching justified
Storage: messages 4KB × 10M/day = 40GB/day → partitioned store; 90-day hot retention
```

### 2.3 High-level architecture

```mermaid
flowchart LR
    U["Browser / app<br/>(SSE client)"] --> CDN["CDN<br/>(static assets)"]
    CDN --> GW["API Gateway<br/>(auth, rate limit, request-id)"]
    GW --> CHAT["Chat service<br/>(stateless pods)"]
    CHAT --> HIST[("History store<br/>Postgres, partitioned")]
    CHAT --> CACHE[("Redis<br/>sessions, rate limits")]
    CHAT --> MODELS["Model gateway<br/>(routing, fallback, breaker)"]
    MODELS --> P1["Provider A (premium)"]
    MODELS --> P2["Provider B (cheap)"]
    CHAT --> Q["Async queue"] --> W["Workers: feedback,<br/>moderation, analytics"]
    GW --> OBS["Tracing/metrics pipeline"]
```

**Components explained:**

- **API Gateway** — auth (JWT), per-user rate limit (Redis token bucket), request-id
  inject, request size caps.
- **Chat service (stateless)** — validates messages, loads trimmed history
  ([context budget](../deep-learning/llm-fundamentals.md)), calls model gateway,
  **streams SSE** back; cleanup on client disconnect.
- **Model gateway** — the AI-specific crown jewel: model routing (cheap-first by
  classifier), timeout+retry+breaker ([reliability](../production-ai/reliability-observability.md)),
  fallback model, token accounting per user, prompt-cache coordination.
- **History store** — partitioned by time/user; conversation fetch with
  `WHERE user_id=? ORDER BY created_at DESC LIMIT 20` (composite index).
- **Workers** — moderation (output screening), feedback aggregation, usage analytics.

### 2.4 Data model

```sql
users(id, email, plan)
conversations(id, user_id, title, model_pref, created_at)
messages(id, conversation_id, role, content, tokens_in, tokens_out,
         model_id, latency_ms, feedback, created_at)   -- partition by created_at
usage_daily(user_id, day, tokens_in, tokens_out, cost_cents)  -- rollup table
```

### 2.5 APIs

```text
POST /v1/chat/stream        (SSE; body: conversation_id, message, model_pref)
POST /v1/conversations      → 201 + id
GET  /v1/conversations?cursor=&limit=20
GET  /v1/conversations/{id}/messages?cursor=
POST /v1/feedback           {message_id, rating}
GET  /v1/usage/me
```

Streaming contract: `data: {"delta": "..."}` → `data: {"usage": {...}}` →
`data: [DONE]`; errors mid-stream as `data: {"error": "..."}`.

### 2.6 Bottlenecks, failures, tradeoffs

- **Provider outage** → breaker + fallback model + degraded banner
  ([resilience stack](../production-ai/reliability-observability.md)).
- **Token throughput spike** → queue non-realtime paths; provider quota pre-negotiated;
  multi-provider.
- **Cost runaway** → per-user daily budget, routing, prompt caching, context trimming.
- **Tradeoff:** SSE vs WebSockets — SSE simpler + HTTP/2-friendly for one-way streams
  (chosen); WebSockets jab bidirectional (voice) chahiye.
- **Security** — injection screening, PII policy, tenant checks
  ([security](../production-ai/ai-security.md)).

## 3. Design B — Scalable enterprise RAG system

### 3.1 Requirements & assumptions

- **Functional:** 100k documents (PDF/DOCX), 500 users, tenant ACLs, citations, freshness
  (hourly updates), admin console.
- **Non-functional:** p95 ask < 4s (incl. first token), ingest throughput 50 docs/min,
  retrieval recall@10 ≥ 0.85 on eval set, cost budget.

### 3.2 Capacity estimation

```text
Corpus: 100k docs × 10 pages × 800 tokens = 800M tokens → chunked @500 tokens
  → ~1.6M chunks (+ overlap → ~1.9M)
Embeddings: 1.9M × 1536 × 4B ≈ 12GB raw; +HNSW overhead ≈ 30–40GB (single node OK;
  shard at 10× scale)
Query: 200 users × 20 questions/day = 4k/day ≈ 0.05 QPS avg (peak 2 QPS) — retrieval
  cheap; LLM tokens dominate cost
Ingestion: 50 docs/min = 5 pages/sec → embed calls batched (GPU/API quota planning)
```

### 3.3 Architecture

```mermaid
flowchart TB
    subgraph Ingest["Ingestion (async)"]
        S3[("Object storage")] --> PIPE["Ingest workers<br/>(parse→clean→chunk)"]
        PIPE --> CTX["Contextual enrichment<br/>(optional LLM)"]
        CTX --> EMB["Embedding service<br/>(batched)"]
        EMB --> VDB[("pgvector<br/>HNSW cosine")]
        PIPE --> META[("Postgres: docs, chunks,<br/>status, ACLs")]
    end
    subgraph Query["Query path"]
        GW["Gateway + auth"] --> RET["Retriever<br/>(hybrid: BM25 + ANN)"]
        META --> RET
        VDB --> RET
        RET --> RR["Cross-encoder rerank"]
        RR --> ASM["Context assembly + budget"]
        ASM --> LLM["Grounded LLM + citations"]
        LLM --> EVAL["Eval sampling<br/>(faithfulness audit)"]
    end
```

**Components explained:**

- **Ingest workers** — queue-driven, idempotent (doc version hash), status tracking
  ([chunking](../rag/ingestion-chunking.md)); parse failures → retry + DLQ.
- **ACL-aware retriever** — tenant/user filters **pre-search** (server-side); hybrid
  dense+BM25 + RRF + rerank ([advanced retrieval](../rag/advanced-retrieval.md)).
- **Context assembly** — parent-child chunks, token budget, dedupe, document order.
- **Grounded generation** — refusal path + citations; T≈0–0.2.
- **Eval sampling** — production traffic ka % faithfulness-audit
  ([evaluation](../rag/evaluation-production.md)).

### 3.4 Data model

```sql
documents(id, tenant_id, title, source_uri, version, status, ingested_at)
chunks(id, doc_id, parent_id, seq_no, content, token_count, meta jsonb)
chunk_embeddings(chunk_id, embedding vector(1536))  -- HNSW cosine index
acl(doc_id, user_id | group_id, permission)
query_logs(id, user_id, question, latency_ms, feedback, sampled_eval jsonb)
```

### 3.5 APIs

```text
POST /v1/documents            (multipart/presigned; async 202 + job id)
GET  /v1/documents/{id}/status
POST /v1/rag/ask              → {answer, citations[], retrieval_meta}
POST /v1/rag/ask/stream       (SSE)
GET  /v1/eval/report?period=
```

### 3.6 Bottlenecks, failures, tradeoffs

- **Embedding backlog** → batch + queue depth autoscale; model change = full re-embed
  (dual index migration).
- **Recall miss** → hybrid + multi-query; monitor recall@k on golden set weekly.
- **Stale data** → versioned incremental ingestion, atomic swap.
- **Cost** → embedding cache, cheap reranker vs LLM-rerank, context budget trim.
- **Tradeoffs:** pgvector (ops simplicity) vs dedicated vector DB (scale); HNSW
  (recall/latency) vs IVF (memory); cross-encoder rerank (quality) vs latency budget.

## 4. Condensed blueprints (other classic designs)

### 4.1 Document ingestion pipeline
Upload → presigned S3 → queue → parse workers (OCR optional) → chunk → embed → index →
status API. Key points: idempotent versions, partial-failure recovery, DLQ, priority
queues (interactive vs bulk).

### 4.2 LLM inference gateway (multi-provider)
Single API → router (model selection by classifier/config) → per-provider clients
(timeout/retry/breaker) → response normaliser → usage metering → streaming passthrough.
Key points: provider abstraction, cost dashboards, circuit breakers, key vault.

### 4.3 AI research agent platform
Task API → orchestration (LangGraph-style state machine) → tool services (search, browse,
code) → sandbox execution → report generator → review gate (human approval). Key points:
checkpoints/resume, budget caps, tool allowlists, audit trail
([agents](../agentic-ai/agent-fundamentals.md)).

### 4.4 Semantic search engine
Crawler/connectors → index pipeline (embed) → query service (hybrid) → reranker →
results with snippets. Key points: freshness (re-crawl schedules), dedupe, multilingual
embeddings, geo/ACL filters.

## 5. Interview delivery tips

- Numbers pehle bolo (estimates) — credibility instantly.
- Diagram ko narrate karo: "request yahan se → yeh hota hai..."
- Ek component deep dive offer karo ("chahe to model gateway detail me kholu?").
- Tradeoff table likho — alternatives + kyun rejected.
- AI-specific signals: token budgets, streaming, evals, cost routing, injection defence —
  yeh AI-round me differentiate karte hain.

## 6. Quick Revision

- Chat app: gateway → stateless chat → model gateway (routing/fallback) → SSE.
- RAG: async ingestion + ACL-aware hybrid retrieval + rerank + grounded streaming.
- Har design: estimate → architecture → data model → APIs → bottlenecks → tradeoffs.

<div class="atlas-quiz" data-title="Quick Quiz — AI System Designs I">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "ChatGPT-style multi-turn web app me token streaming (SSE) ke dauran horizontal scaling ke saath conversation state kahan store honi chahiye?",
      "options": [
        "Sirf ek worker process ki local RAM list me",
        "External durable store (PostgreSQL + Redis cache) me taaki koi bhi stateless API pod request handle kar sake",
        "PNG file ke andar",
        "Static CSS file me"
      ],
      "answer": 1,
      "explain": "Stateless API servers ko external DB/Redis store ke saath pair karne se load balancing, failover, aur multi-worker scaling seamless ho jaati hai."
    },
    {
      "q": "High-throughput streaming LLM API me per-user abuse rokne ke liye token bucket / sliding-window rate limiter kahan lagaya jaata hai?",
      "options": [
        "API Gateway / middleware layer par Redis counters ke saath (RPM + TPM dono track karke)",
        "LLM generation complete hone ke 1 ghante baad",
        "Sirf browser localStorage me",
        "Vector index build step par"
      ],
      "answer": 0,
      "explain": "Edge/gateway par Redis-backed RPM aur TPM rate limits downstream GPU inference capacity ko exhaust hone se bachate hain."
    }
  ]
}
</script>
</div>

## 7. Related Chapters & References

- [Fundamentals](fundamentals.md) · [Distributed Systems](distributed-systems.md) ·
  [RAG module](../rag/index.md) · [Projects](../projects/index.md)

**References** (verified 2026-12-18): System Design Primer —
[github.com/donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer);
Anthropic contextual retrieval — [anthropic.com/news/contextual-retrieval](https://www.anthropic.com/news/contextual-retrieval)
