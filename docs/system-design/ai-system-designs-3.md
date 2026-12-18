---
title: AI System Designs III — MCP Platform, Gateway, Router, Eval, Search & Multi-Tenant SaaS
---

# AI System Designs III — MCP Platform, Gateway, Router, Eval, Search & Multi-Tenant SaaS

## 1. Introduction

Yeh Part 17 ka teesra aur final system-design volume hai — **Designs 7–12** cover karta hai (Designs 1–2 [AI System Designs](ai-system-designs.md) me aur Designs 3–6 [AI System Designs II](ai-system-designs-2.md) me hain):

| # | Design | Core AI-specific challenge |
|---|---|---|
| 7 | MCP Tool Platform | N+M tool discovery, capability negotiation, permission boundaries, tenant auth, sandboxing |
| 8 | LLM Inference Gateway | Multi-provider normalization, quotas, fallback, semantic/exact caching, cost ledger |
| 9 | Model Routing Service | Cost/latency/quality Pareto routing, classifier + confidence cascade, shadow eval |
| 10 | LLM Evaluation Platform | Offline golden regression gates, online sampling, LLM-as-judge bias control, prompt diffs |
| 11 | Semantic Search Engine | Hybrid lexical + HNSW vector shards, freshness lag, metadata pre/post-filtering |
| 12 | Multi-Tenant AI SaaS | Strict tenant isolation (DB/vectors/cache/keys), noisy-neighbor limits, BYOK, billing |

Har design same interview-grade discipline follow karta hai: **requirements & assumptions → capacity math → Mermaid architecture + component breakdown → low-level mechanics → DB/API design → data flow → bottlenecks → failures → security → cost → scaling → tradeoffs → interview Q&A.** Numbers illustrative hain — interview me apni assumptions bol kar math derive karo.

---

## 2. Design 7 — MCP Tool Platform

**Interview prompt:** "Design an enterprise Model Context Protocol (MCP) tool platform jahan 50+ internal teams apne tools/resources publish karein aur IDE/chat/agent hosts unhe safely invoke kar sakein."

### 2.1 Requirements & assumptions

- **Functional:** Server registry (`STDIO` local packages + `Streamable HTTP` remote servers); capability negotiation & tool discovery (`tools/list`, `resources/read`); OAuth/JWT caller identity forwarding; per-tool RBAC + human approval flags for destructive writes; audit log; rate limits per server/tool.
- **Non-functional:** Tool discovery latency p95 < 40 ms (cached catalog); proxy overhead < 15 ms; 99.95% availability; zero confused-deputy privilege escalation.
- **Assumptions:** 200 MCP servers, 2,500 tools, 20,000 active hosts/users, 500 tool calls/s peak.

### 2.2 Capacity estimation

```text
Tool catalog:    2,500 tools × 2 KB JSON schema = 5 MB total (fits easily in Redis + pod memory)
Discovery rate:  20k hosts × 1 refresh/5 min ≈ 67 req/s -> served from cached registry
Tool calls:      500/s peak; avg payload 4 KB -> 2 MB/s internal traffic
Audit log:       500/s × 8 h peak + 25% off-peak ≈ 25M rows/day × 500 B ≈ 12.5 GB/day (partitioned)
```

### 2.3 High-level architecture

```mermaid
flowchart LR
    Host["MCP Host\n(IDE / Agent / App)"] -->|"Streamable HTTP + OAuth"| Proxy["MCP Policy Proxy\n(auth, RBAC, rate limit, schema check)"]
    Proxy --> Reg[("Tool Registry\nPostgres + Redis cache")]
    Proxy -->|"Approval required?"| Gate["Human Approval Service"]
    Proxy --> S1["Remote MCP Server A\n(SQL Read-Only)"]
    Proxy --> S2["Remote MCP Server B\n(Ticketing / Jira)"]
    Proxy --> SB["Sandboxed Runner\n(ephemeral container)"]
    Proxy --> Bus["Kafka Audit Bus"]
    Bus --> Audit[("Partitioned Audit Store")]
```

**Diagram kya batata hai:** Host seedha backend systems se baat nahi karta — saari calls **MCP Policy Proxy** se guzarti hain. Proxy caller JWT verify karta hai, tool schema validate karta hai, destructive tools par approval check karta hai, aur downstream MCP server ko scoped token forward karta hai.

**Components explained:**

- **MCP Policy Proxy:** Transport termination (`Streamable HTTP`), JSON-RPC framing, schema validation against registered JSON Schema, per-tenant & per-tool rate limits.
- **Tool Registry:** Versioned tool manifests, risk tier (`read`, `write`, `admin`), deprecation flags.
- **Human Approval Service:** Pending action tokens when a write tool requires interactive user confirmation.
- **Sandboxed Runner:** Code/file tools ke liye network-restricted ephemeral containers.

### 2.4 Low-level components & APIs

- **Confused-deputy defense:** Proxy caller ka `sub` + `tenant_id` signed short-lived delegation token me daalta hai; server kabhi client-supplied `user_id` string par trust nahi karta.
- **API example:** `POST /mcp` JSON-RPC `{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"query_metrics","arguments":{"sql":"SELECT ..."}}}`.

### 2.5 Bottlenecks, failures, security & tradeoffs

- **Bottleneck:** Slow downstream server blocking proxy worker pool -> strict per-tool timeouts + bulkhead pools per server.
- **Failure:** Broken server version -> pin tool manifests by semver + instant registry rollback.
- **Tradeoff:** Central proxy adds ~10 ms hop vs direct host-to-server, lekin enterprise RBAC, audit, aur SSRF prevention ke liye essential hai.

### 2.6 Interview discussion points

- *MCP HTTP+SSE vs Streamable HTTP?* Streamable HTTP current spec hai — stateless HTTP POST + optional SSE stream, load balancers ke saath clean chalta hai.
- *Prompt injection via tool output?* Resource/tool responses ko untrusted data mark karke separate message role + output schema validation lagate hain.

---

## 3. Design 8 — LLM Inference Gateway

**Interview prompt:** "Design a centralized LLM Inference Gateway jo engineering teams ko unified OpenAI-compatible API, quota enforcement, fallback, caching aur cost attribution de."

### 3.1 Requirements & assumptions

- **Functional:** Single `POST /v1/chat/completions` endpoint; provider adapters (NVIDIA NIM, self-hosted vLLM, cloud providers); virtual API keys per team; RPM/TPM quotas; exact & semantic caching; automatic fallback chains; cost ledger.
- **Non-functional:** Gateway overhead p95 < 20 ms; 99.99% availability; zero silent budget overruns.
- **Assumptions:** 3,000 req/s peak across 150 internal teams; 30% requests cacheable or repeatable evals.

### 3.2 Capacity estimation

```text
Requests:     3,000 req/s peak; avg 800 in + 300 out tokens = 1,100 tokens/req
Token rate:   3,000 × 1,100 = 3.3M tokens/s peak across providers
Redis TPM:    Atomic Lua token-bucket check per virtual key = ~3,000 ops/s (trivial for 1 Redis shard)
Exact cache:  10M entries × 2 KB = 20 GB Redis cluster (30% hit rate saves 30% upstream spend)
```

### 3.3 High-level architecture

```mermaid
flowchart LR
    App["Internal Service"] --> LB["L7 Load Balancer"]
    LB --> GW["Inference Gateway Pods\n(auth, TPM/RPM Lua, PII scrub)"]
    GW <--> Cache[("Redis\nExact/Semantic Cache + Quotas")]
    GW --> CB["Circuit Breaker + Fallback Engine"]
    CB --> P1["NVIDIA NIM Endpoint"]
    CB --> P2["Self-Hosted vLLM Cluster"]
    GW --> Kafka["Usage Events"] --> Billing[("Postgres Cost Ledger")]
```

**Diagram kya batata hai:** Request auth/PII/cache checks ke baad circuit-breaker layer decide karti hai ki primary provider healthy hai ya fallback cluster par failover karna hai. Token usage async Kafka → Postgres ledger me settle hota hai.

### 3.4 Low-level components, failures & tradeoffs

- **TPM reservation:** Pre-reserve estimated tokens (`max_tokens + prompt_tokens`) before upstream call, then reconcile exact `usage` on completion.
- **Circuit breaker:** Per `(provider, model)` error rate > 5% over 30s -> open circuit, route to healthy backup model with compatible tool-calling capability.
- **Tradeoff:** Semantic cache false-positive risk (slightly different query gets wrong cached answer) -> default **exact hash cache** for prod, opt-in semantic cache with high cosine threshold (>= 0.96) for FAQ workloads.

### 3.5 Interview discussion points

- *PII leakage prevention?* Gateway ingress par regex/NER scrubber (`email`, `phone`, `ssn`) + per-route policy (`strict-private` forces self-hosted vLLM).

---

## 4. Design 9 — Model Routing Service

**Interview prompt:** "Design an intelligent Model Router jo easy queries ko fast/cheap small models par bheje aur complex queries ko large reasoning models par — without hurting accuracy."

### 4.1 Requirements & assumptions

- **Functional:** Route by latency SLA, cost budget, required capabilities (vision, JSON schema, tools), and query complexity; confidence-based cascade (try small -> escalate if low confidence/invalid JSON); shadow A/B evaluation.
- **Non-functional:** Routing decision < 10 ms; measurable cost reduction (>= 40%) with < 2% quality drop vs always-large baseline.
- **Assumptions:** 1,000 req/s; 65% simple/extraction queries, 35% complex reasoning/coding.

### 4.2 High-level architecture

```mermaid
flowchart LR
    Req["Prompt + Constraints\n(max_cost, max_latency, tools)"] --> Rules["Hard Filter\n(capabilities, privacy, SLA)"]
    Rules --> Clf["Fast Complexity Classifier\n(tiny encoder / logistic features < 5ms)"]
    Clf -->|"simple (65%)"| Small["Small Fast Model\n(8B / low cost)"]
    Clf -->|"complex (35%)"| Large["Large Frontier / NIM Model"]
    Small --> Check{"Schema valid &\nconfidence >= tau?"}
    Check -->|"yes"| Out["Return Response"]
    Check -->|"no (cascade ~10%)"| Large
    Large --> Out
```

**Diagram kya batata hai:** Hard filter pehle invalid models hatata hai (e.g., if `tools` needed, drop non-tool models). Fast classifier complexity score nikalta hai. Agar small model fail ya low-confidence de to cascade seamlessly large model par escalate karta hai.

### 4.3 Capacity & math

```text
Always-large cost: 1,000 req/s × $0.005 = $5.00/s
Routed (58% small @ $0.0005 + 42% large @ $0.005):
  0.58×0.0005 + 0.42×0.005 = $0.00239/s -> ~52% cost reduction!
Classifier latency: ~3 ms on CPU ONNX tiny-bert / TF-IDF+LR
```

### 4.4 Tradeoffs & interview points

- **Cascade latency penalty:** Escalated 10% requests ko small + large dono latency lagti hai -> interactive streaming UI me cascade sirf pre-first-token validation ya non-streaming tasks me use karo.
- **Drift:** Logged shadow evaluations (5% traffic sent to both models) threshold `tau` ko calibrate rakhte hain.

---

## 5. Design 10 — LLM Evaluation Platform

**Interview prompt:** "Design an LLM & RAG Evaluation Platform for CI regression gates + production quality monitoring."

### 5.1 Requirements & assumptions

- **Functional:** Versioned golden datasets; deterministic metrics (exact match, JSON validity, `hit@k`, `MRR`, `nDCG`); LLM-as-judge rubrics (faithfulness, relevance); side-by-side prompt/model diff; CI pass/fail gate; production trace sampling.
- **Non-functional:** 500-item CI suite < 3 min; reproducible scoring; pairwise bias mitigation (position swap).

### 5.2 High-level architecture

```mermaid
flowchart LR
    CI["GitHub PR / Prompt Change"] --> Runner["Eval Orchestrator\n(async worker pool)"]
    DS[("Versioned Golden Datasets")] --> Runner
    Runner --> Target["Target App / Prompt / Model"]
    Target --> Det["Deterministic Scorers\n(hit@k, regex, schema)"]
    Target --> Judge["Judge Pool\n(rubric + position swap)"]
    Det --> Agg["Scorecard & Diff Gate"]
    Judge --> Agg
    Agg --> DB[("Eval History DB")]
    Prod["Prod Traces (2% sample)"] --> Runner
```

**Diagram kya batata hai:** Prompt/model badalte hi CI eval orchestrator async worker pool se golden dataset run karta hai. Deterministic metrics + pairwise LLM-judge scores history DB me store hote hain; regression threshold breach hone par PR block hota hai.

### 5.3 Failures, bias & interview points

- **Judge bias:** Position bias (prefers option A) aur verbosity bias (prefers longer answers) -> randomize A/B order, grade against explicit rubric criteria, aur 100 human-labeled calibration samples par judge accuracy measure karo.
- **Cost control:** Tiered evals — fast deterministic checks har commit par, full LLM-judge suite merge/nightly par.

---

## 6. Design 11 — Semantic Search Engine

**Interview prompt:** "Design a low-latency Hybrid Semantic Search Engine over 100M documents with real-time updates and metadata filtering."

### 6.1 Requirements & assumptions

- **Functional:** Text + metadata ingest; incremental updates/deletes; hybrid BM25 + dense vector search with RRF; ACL/tenant/date filtering; cross-encoder rerank on top-50.
- **Non-functional:** p95 query latency < 120 ms; fresh document searchable < 10 s; 99.9% availability.
- **Assumptions:** 100M chunks, 768-dim float16/int8 embeddings, 2,000 QPS peak.

### 6.2 Capacity estimation

```text
Raw vectors:   100M × 768 × 2 B (fp16) ≈ 153 GB
HNSW graph:    ~1.5× overhead -> ~230 GB RAM (or ~75 GB with scalar int8 quantization)
Sharding:      8 shards × ~30 GB RAM each (with 2 replicas = 16 nodes)
QPS per shard: 2,000 QPS scatter-gather -> 2,000 QPS/shard, 30 ms budget per shard
```

### 6.3 High-level architecture

```mermaid
flowchart LR
    Ing["Ingest Stream (Kafka)"] --> Emb["Batch Embedder (GPU)"]
    Emb --> Router["Shard Router (hash doc_id)"]
    Router --> Shards["Search Shards 1..8\n(BM25 + HNSW + Metadata Bitmaps)"]
    Q["Query"] --> Coord["Query Coordinator"]
    Coord --> Shards
    Shards -->|"top-50 per shard"| RRF["RRF Merge"]
    RRF --> Rerank["Cross-Encoder Reranker (top-50 -> top-10)"]
```

### 6.4 Key engineering decisions

- **Pre-filtering vs post-filtering:** Selective ACL filter (e.g. `tenant_id` matching 0.5% docs) par post-filtering top-k empty de sakta hai! Isliye HNSW graph traversal ke andar **filtered HNSW** (bitmap check per visited node) ya **per-tenant partition/collection** use karte hain.
- **Deletes:** Soft-delete bitmap immediately hides deleted IDs; background compaction segment merge karta hai.

---

## 7. Design 12 — Multi-Tenant AI SaaS Application

**Interview prompt:** "Design a B2B Multi-Tenant AI SaaS (Slack/Docs/CRM assistant) serving 10,000 organizations with enterprise security and per-tenant billing."

### 7.1 Requirements & assumptions

- **Functional:** SSO/OIDC + RBAC; tenant-isolated RAG & conversation history; optional BYOK (Bring Your Own Key) / data residency; per-tenant rate limits & token billing; usage dashboard.
- **Non-functional:** **Zero cross-tenant data leakage** (P0 security invariant); noisy-neighbor isolation; 99.95% uptime.
- **Assumptions:** 10,000 orgs (95% SMB, 5% large enterprise), 5,000 req/s peak.

### 7.2 High-level architecture

```mermaid
flowchart TB
    User["Org User (JWT / API Key)"] --> Edge["API Gateway\n(JWT verify -> derive tenant_id)"]
    Edge --> Limiter["Tenant Fair Queue + Redis Quota"]
    Limiter --> App["Stateless AI App Pods"]
    App --> PG[("Postgres\nRow-Level Security (tenant_id)")]
    App --> Vec[("Vector Store\nShared HNSW + tenant partition / Enterprise dedicated")]
    App --> KMS["KMS / Vault\n(per-tenant DEK + optional BYOK)"]
    App --> Meter["Usage & Billing Pipeline"]
```

**Diagram kya batata hai:** `tenant_id` hamesha verified JWT/API-key se derive hota hai — request body se kabhi nahi. Har DB table par **PostgreSQL Row-Level Security (RLS)** enforced hoti hai taaki ek application bug bhi cross-tenant rows return na kar sake.

### 7.3 Isolation tiers, noisy neighbors & tradeoffs

- **Tiered isolation:** SMB tenants shared pool with RLS + `tenant_id` partition key; regulated Enterprise tenants dedicated vector namespace / dedicated DB schema + KMS customer-managed key.
- **Noisy-neighbor protection:** Bulk ingestion queues alag worker pool par + weighted fair queuing per tenant + per-tenant concurrent stream caps.
- **Cache key discipline:** Har cache key me `tenant_id + acl_role_hash` mandatory prefix hota hai — warna Tenant A ka cached answer Tenant B ko mil sakta hai!

---

## 8. Quick Revision (Designs 7–12)

- **MCP Platform:** Policy proxy enforces auth, JSON Schema, RBAC, approval gates, and confused-deputy defense over `Streamable HTTP`.
- **LLM Gateway:** Virtual keys, Redis Lua TPM/RPM quotas, exact caching, circuit breakers, async billing ledger.
- **Model Router:** Hard capability filter → fast complexity classifier → confidence cascade → shadow evaluation.
- **Eval Platform:** Versioned golden sets + deterministic metrics + bias-mitigated LLM judge + CI PR gate.
- **Semantic Search:** Sharded BM25 + HNSW (int8/fp16) + bitmap-filtered traversal + RRF + cross-encoder rerank.
- **Multi-Tenant SaaS:** Server-derived `tenant_id`, Postgres RLS, tenant-prefixed cache keys, fair queues, tiered enterprise isolation.

<div class="atlas-quiz" data-title="Quick Quiz — AI System Designs III">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "LLM Inference Gateway / Model Router query complexity dekh kar simple requests ko fast small model par aur hard tasks ko frontier model par bhejta hai — isse kya achieve hota hai?",
      "options": [
        "Cost aur median latency me dramatic reduction bina complex-task quality lose kiye",
        "Har request ki latency 10x badh jaati hai",
        "Security keys expose ho jaati hain",
        "Embeddings delete ho jaati hain"
      ],
      "answer": 0,
      "explain": "Cascaded/classifier-based model routing easy queries saste low-latency model se handle karke overall unit economics aur TTFT optimize karta hai."
    },
    {
      "q": "Multi-tenant AI SaaS platform me customer A ka vector data customer B ko kabhi leak na ho, iske liye kaunsa combination essential hai?",
      "options": [
        "System prompt me warning likhna",
        "Per-tenant isolation (namespace/partition key + mandatory server-side auth middleware filter + audit logs)",
        "Browser dark mode on rakhna",
        "Same cache key bina tenant_id ke share karna"
      ],
      "answer": 1,
      "explain": "Vector queries, semantic caches, aur SQL tables har jagah `tenant_id` key/partitioning aur server-side auth enforcement non-negotiable hai."
    }
  ]
}
</script>
</div>

## 9. Related Chapters & References

- **Previous:** [AI System Designs (Designs 1–2)](ai-system-designs.md) · [AI System Designs II (Designs 3–6)](ai-system-designs-2.md)
- **Foundations:** [Fundamentals](fundamentals.md) · [Distributed Systems](distributed-systems.md)
- **Capstone:** [Project 08 — AI Engineering Capstone](../projects/index.md)
- **References** (verified 2026-12-18): MCP Specification ([modelcontextprotocol.io](https://modelcontextprotocol.io/)); PostgreSQL Row Security ([postgresql.org/docs/current/ddl-rowsecurity.html](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)); OWASP Multi-Tenant & LLM Security ([owasp.org](https://owasp.org/)).
