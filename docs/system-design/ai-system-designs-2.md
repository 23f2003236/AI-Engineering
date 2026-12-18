---
title: AI System Designs II — Streaming API, Ingestion, Research Agent & Multi-Agent Workflow
---

# AI System Designs II — Streaming API, Ingestion, Research Agent & Multi-Agent Workflow

## 1. Introduction

Yeh Part 17 ka doosra designs page hai. [AI System Designs](ai-system-designs.md) me
**Design 1 (ChatGPT-style streaming chat app)** aur **Design 2 (scalable enterprise RAG)**
full worked hain; yeh page unhi discipline me **Designs 3–6** cover karta hai:

| # | Design | Core AI-specific challenge |
|---|---|---|
| 3 | Streaming LLM API (token streaming gateway) | SSE vs WebSocket, backpressure, cancel/resume, usage accounting |
| 4 | Document ingestion pipeline | Idempotency, versioning, DLQ, priority queues, model-change reprocess |
| 5 | AI research agent platform | Checkpoint/resume, budgets, sandboxing, approval gates, audit |
| 6 | Multi-agent workflow platform | Topologies, shared state, handoffs, failure isolation, evals |

Har design same 13-part skeleton follow karta hai: requirements & assumptions → capacity
estimation → high-level architecture (Mermaid + explanation) → low-level components →
database design → API examples → data flow → bottlenecks → failure scenarios → security →
cost → scaling decisions → tradeoffs → interview discussion points. Numbers **illustrative**
hain (unit costs aur prices assume kiye gaye hain) — interview me apne assumptions bolke
numbers derive karo, rat-ta nahi. Companion page:
[AI System Designs III](ai-system-designs-3.md) (Designs 7–12).

---

## 2. Design 3 — Streaming LLM API (Token Streaming Gateway)

**Interview prompt:** "Design a token-streaming LLM gateway jo multi-provider models ko
stream kare — SSE/WebSocket, cancel, reconnect, backpressure, usage accounting."

### 2.1 Requirements & assumptions

- **Functional:** `POST /v1/chat/completions` (OpenAI-compatible shape) with
  `stream: true`; SSE default transport, WebSocket optional (bidirectional / voice /
  agent sessions); clients multiple providers (Provider A, Provider B, self-hosted
  cluster) through adapters; client cancel; reconnect from last seen event; fan-out
  (telemetry/moderation taps + multiple subscribers on one stream); accurate usage
  accounting per API key; per-key rate limits.
- **Non-functional:** gateway-added overhead p95 TTFT < 50 ms; p95 inter-token gap
  overhead < 10 ms; availability 99.95%; no silent billing drift (reconcile daily vs
  provider usage APIs); zero data-plane dependency on Postgres per token.
- **Assumptions:** 10,000 concurrent streams at peak; avg response 400 output tokens at
  ~50 tok/s → ~8 s stream; avg input 1,000 tokens; 3 providers with different SSE
  dialects; one gateway region for math, multi-region later (Section 2.12).

### 2.2 Capacity estimation

```text
Streams:      10,000 concurrent peak; avg stream 8 s (400 out tokens @ 50 tok/s)
New streams:  10,000 ÷ 8 s = 1,250/s peak
Daily volume: 8 h at 1,250/s + 16 h at 25% (312/s) = 36M + 18M = 54M streams/day
              → avg 54M ÷ 86,400 ≈ 625/s
Events:       400 token deltas + ~3 control events per stream
              peak = 10,000 streams × 50 tok/s = 500k token-events/s
              bytes: 500k × ~200 B/event = 100 MB/s egress ≈ 0.8 Gbps (peak)
Gateway pods: assume 50k SSE events/s per pod (I/O-bound, small JSON frames)
              → 500k ÷ 50k = 10 pods; + AZ spread & headroom ×1.8 → 18 pods (3 AZ × 6)
Upstream quota: 10k concurrent provider streams and
              10k × 50 = 500k output tok/s ≈ 30M output tokens/min aggregate
              → #1 capacity negotiation item; spread across ≥2 providers
Resume buffer: last 200 events/stream × 300 B = 60 KB × 10k = 600 MB Redis (TTL 15 min)
Usage ledger: 54M rows/day × ~400 B ≈ 22 GB/day raw (+index ~30 GB/day)
              → 90-day hot ≈ 2.7 TB (monthly partitions); hourly rollups negligible
Rate limits:  625/s avg, 1,250/s peak → single Redis cluster easily (Lua token bucket)
```

### 2.3 High-level architecture

```mermaid
flowchart LR
    C["Client<br/>(SSE or WebSocket)"] --> LB["L7 load balancer<br/>(HTTP/2, long idle timeout)"]
    LB --> GW["Stream gateway pods<br/>(auth, limits, SSE writer)"]
    GW <--> R[("Redis<br/>stream state, resume ring buffer,<br/>rate limits, cancel flags")]
    GW --> AD["Provider adapters<br/>(dialect normalize)"]
    AD --> PA["Provider A"]
    AD --> PB["Provider B"]
    AD --> SH["Self-hosted cluster"]
    GW --> K["Kafka event bus"]
    K --> MET["Usage meter<br/>(idempotent upsert)"]
    MET --> PG[("Postgres<br/>usage ledger + rollups")]
    K --> MOD["Moderation / audit taps"]
    GW --> OBS["Metrics + traces"]
```

**Diagram kya batata hai:** client se request L7 LB hoke stateless-ish gateway pod par
aati hai; pod provider adapter ke through upstream stream kholta hai, canonical SSE
events me normalize karke client ko flush karta hai. **Per-token data path me Redis ya
Postgres nahi hai** — Redis sirf stream metadata, resume buffer, cancel flags aur rate
limits ke liye hai; usage events Kafka pe async jaate hain taaki billing slow-path ho.
Yeh separation hi 500k events/s par gateway ko sasta rakhta hai.

**Components explained:**

- **L7 LB** — HTTP/2 multiplexing (browser HTTP/1.1 me ~6 connections/origin tak
  limited hota hai), idle timeout stream duration se lamba, response buffering off.
- **Stream gateway pod** — API key auth, per-key limits, upstream call, SSE parser,
  normalizer, per-connection bounded queue, heartbeat, cancellation, usage emit.
- **Redis** — `stream:{id}:meta` (status, owner pod, lease), `stream:{id}:buf` (last N
  sequenced events for resume), `stream:{id}:cancel`, `rl:{key}` counters.
- **Provider adapters** — provider-specific SSE quirks ko canonical event schema me
  convert karte hain; isolate karte hain taaki naya provider = naya adapter, gateway
  core untouched.
- **Kafka → usage meter → Postgres** — request_id-keyed idempotent ledger; rollups
  per key/hour; reconciliation job provider invoices se compare karta hai.

### 2.4 Low-level components

- **Canonical event schema:** `start` → `delta`* → `usage` → `done` (+ `error`,
  `reset`). Har event pe monotonic `seq` = SSE `id:`. Client aur internal taps same
  schema dekhte hain.
- **SSE framing:** `Content-Type: text/event-stream`; `Cache-Control: no-cache,
  no-transform`; `X-Accel-Buffering: no`; `retry: 2000`; comment heartbeat `: ping`
  every 15 s (proxy idle timeouts se bachav); terminal `data: [DONE]`
  (OpenAI-compatible clients ke liye). SSE parser TCP chunks ko frame boundary tak
  buffer karta hai — ek `data:` line multiple TCP reads me aa sakti hai.
- **Provider normalization:** kuch providers pehla chunk role-only bhejte hain, kuch
  usage sirf final chunk me dete hain (request flag ke saath), kuch keep-alive
  comments bhejte hain, error formats alag hote hain — adapter sab canonical banata
  hai. Usage field provider final chunk se hi billing ka source of truth hai.
- **Backpressure (slow client):** per-connection bounded queue (e.g., 64 events).
  Queue bharne par **delta coalescing** — pending text deltas ek event me merge
  (semantics same: text concatenation) — aur bhi bhare to write-deadline ke saath
  connection drop; client resume karta hai. **Rule: upstream reader kabhi block nahi
  hota**, warna provider connection stall → provider-side timeout → cost without output.
- **Cancellation:** client disconnect detect (write error / socket close) → Redis me
  cancel flag + grace period (e.g., 3 s) taaki transient reconnect ke liye generation
  zinda rahe; grace ke baad upstream HTTP request aborted (provider streaming call
  band) → output tokens ka waste rukta hai. Explicit `POST /v1/streams/{id}/cancel`
  kisi bhi pod pe flag set kar sakta hai; owner pod poll/pubsub se uthata hai.
- **Reconnect/resume:** client `Last-Event-ID: <seq>` bhejta hai (EventSource
  automatically karta hai). Gateway Redis ring buffer se missing events replay karta
  hai; stream abhi running + owner alive → live re-attach; finished → final stored
  response; gap/overflow ya owner dead → `event: reset` (client partial discard karke
  retry ya "continue" request bhejta hai).
- **Stream ownership & grace:** upstream call connection se decoupled — client
  disconnect ke baad bhi pod stream ko grace window tak chalata hai (detached mode) aur
  events Redis buffer me likhta hai. Isse mobile network flap par resume kaam karta hai
  bina provider call dobara kiye.
- **Fan-out (teen meanings, teen designs):**
  1. *Tee taps* — usage, audit, moderation ko Kafka pe async copy; bounded, per-tap
     backpressure policy (usage never dropped → local disk spool; moderation cannot
     block streaming → post-hoc flag + async kill).
  2. *Shared stream subscribers* — ek hi generation ko multiple subscribers read karein
     (multi-device, agent UI + logger): hub per-subscriber cursor rakhta hai; slow
     subscriber doosron ko affect nahi karta; opt-in "durable mode" me upstream ek
     stream-runner worker me hota hai aur events Redis Streams me, gateway pods sirf
     relay karte hain (reconnect cross-pod chalta hai; cost: extra hop + Redis write
     amplification).
  3. *Upstream hedges* — TTFT budget miss hone par doosre provider pe parallel request
     (opt-in, cost tradeoff; Section 2.13).
- **Usage accounting:** provider-reported usage → `usage_source=provider`; aborted
  stream jisme usage chunk nahi aaya → local tokenizer estimate
  (`usage_source=estimated`); Kafka event per completed/aborted request; consumer
  `usage_ledger` me `INSERT ... ON CONFLICT (request_id) DO NOTHING`; hourly rollups;
  daily reconciliation vs provider usage API/invoice — drift alert (> 0.5%).
- **Proxies jo streaming todte hain** (production classic — checklist):
  - Reverse proxy response buffering (nginx default `proxy_buffering on` for proxied
    responses → `proxy_buffering off;` ya upstream `X-Accel-Buffering: no`).
  - Gzip/compression middleware jo pura body buffer karta hai — SSE pe compression off
    ya per-event flush.
  - CDN / WAF / API gateway response buffering ya caching (`text/event-stream` bypass +
    cache rules verify karo; provider-specific behavior test karo).
  - LB / ingress idle timeout 30–60 s → heartbeat every 15 s + timeout badhao.
  - `Content-Length` ya app-server middleware jo response collect karta hai; SSE me
    chunked transfer + unbuffered writes chahiye.
  - Corporate/forward proxies aur HTTP/1.1 connection caps; service mesh sidecars.
  - **Defence:** staging se real edge tak ek contract test jo p95 TTFT measure kare aur
    first byte < 1 s assert kare; headers ka unit test alone kaafi nahi.

### 2.5 Database design

```sql
CREATE TABLE streams (
  id             uuid PRIMARY KEY,
  tenant_id      uuid NOT NULL,
  api_key_id     uuid NOT NULL,
  provider       text NOT NULL,
  model          text NOT NULL,
  status         text NOT NULL,          -- streaming | completed | cancelled | failed
  last_seq       bigint NOT NULL DEFAULT 0,
  started_at     timestamptz NOT NULL,
  first_token_at timestamptz,
  ended_at       timestamptz,
  finish_reason  text
);

CREATE TABLE usage_ledger (
  request_id     uuid PRIMARY KEY,       -- one row per logical client request
  tenant_id      uuid NOT NULL,
  api_key_id     uuid NOT NULL,
  model          text NOT NULL,
  tokens_in      integer NOT NULL,
  tokens_out     integer NOT NULL,
  cost_micros    bigint NOT NULL,        -- USD × 10^-6, integer money
  usage_source   text NOT NULL,          -- provider | estimated | reconciled
  attempts       integer NOT NULL DEFAULT 1,
  created_at     timestamptz NOT NULL
) PARTITION BY RANGE (created_at);
-- + monthly partitions; hourly rollup table for dashboards
```

```text
Redis keys:
  rl:{api_key_id}:{window}     token-bucket counters, Lua atomic refill+debit
  stream:{id}:meta             hash {owner_pod, status, provider, lease_until}  TTL 15m
  stream:{id}:buf              list of last 200 canonical events with seq        TTL 15m
  stream:{id}:cancel           cancel flag, TTL 15m
```

`streams` write path best-effort/async hai (lifecycle events Kafka se); billing ka
authoritative record `usage_ledger` hai.

### 2.6 API examples

```http
POST /v1/chat/completions HTTP/1.1
Host: api.example.com
Authorization: Bearer sk-live-...
Content-Type: application/json
Accept: text/event-stream

{
  "model": "auto",
  "messages": [{"role": "user", "content": "SSE vs WebSocket in 3 lines"}],
  "stream": true,
  "stream_options": {"include_usage": true},
  "max_tokens": 512
}
```

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream; charset=utf-8
Cache-Control: no-cache, no-transform
X-Accel-Buffering: no
X-Request-Id: req_01J9Z3K7

retry: 2000
id: 1
event: start
data: {"request_id":"req_01J9Z3K7","model":"provider-b/mid","created_at":"2026-12-18T10:00:00Z"}

id:2
event: delta
data: {"seq":2,"delta":"SSE is "}

: ping

id:27
event: usage
data: {"seq":27,"usage":{"prompt_tokens":18,"completion_tokens":84,"source":"provider"}}

id:28
event: done
data: {"seq":28,"finish_reason":"stop","usage_ref":"req_01J9Z3K7"}

data: [DONE]
```

```http
GET /v1/streams/req_01J9Z3K7/events HTTP/1.1
Accept: text/event-stream
Last-Event-ID: 12
→ replays events 13..N from ring buffer, then live or terminal event

POST /v1/streams/req_01J9Z3K7/cancel
→ 202 {"status":"cancel_requested"}
```

WebSocket variant (bidirectional / voice / agent sessions): `wss://api.example.com/v1/ws`
— client frames `{"type":"start","request_id":"...","payload":{...}}`,
`{"type":"cancel","request_id":"..."}`; server frames canonical JSON events
(`{"type":"delta","seq":12,"delta":"..."}`). Auth: short-lived ticket in first frame ya
header; origin check.

### 2.7 Data flow

1. Client → L7 LB → gateway pod: auth (API key hash lookup, cached), body validation,
   size caps.
2. Rate limit + concurrent-stream cap check (Redis Lua; single round trip).
3. Model alias → provider deployment (create stream row id, write `stream:{id}:meta`).
4. Adapter opens upstream request; pod streams response with TTFT timeout.
5. First upstream token → `start` + first `delta` flushed; first-token metric emitted.
6. Each token frame → normalize → `seq++` → write ring buffer (pipelined) + enqueue to
   client writer + enqueue to Kafka tap; writer coalesces under pressure, flushes per
   event.
7. Client disconnects → owner keeps upstream for grace window, buffers; reconnect with
   `Last-Event-ID` replays + re-attaches; grace expiry → upstream aborted.
8. Upstream finishes → `usage` (provider or estimated) → `done` → `[DONE]`; usage +
   lifecycle events to Kafka.
9. Usage meter consumes idempotently → `usage_ledger` → hourly rollups → dashboards;
   daily reconciliation vs provider usage export.
10. Breaker/metrics updated per attempt; moderation tap scans output async and can
    flag/kill stream.

### 2.8 Bottlenecks

- **Provider concurrency/TPM quota** — asli ceiling (10k concurrent streams, ~30M
  output TPM aggregate); gateway pods scale linearly, provider quota nahi. Multi-provider
  spread + pre-negotiated quota + admission control (429 with `Retry-After`) on
  saturation.
- **Event serialization CPU** at 500k events/s → compact JSON, pre-serialized
  templates, 10 pods with headroom; profile per-pod events/s before capacity commit.
- **Egress bandwidth** ~0.8 Gbps peak + TLS overhead → egress-cost aware region
  placement; gzip generally not worth it for SSE (latency, buffers).
- **Slow clients / half-open TCP** → memory in per-connection queues; coalescing +
  bounded buffers + write deadlines; heartbeat detects dead peers.
- **Redis hot spots** — rate-limit keys per key are fine at 1,250/s peak; resume
  buffer writes at 500k/s are heavy → pipeline + sample (buffer every event only in
  durable mode, else last K with async batching).
- **Kafka/usage pipeline** — 54M usage events/day ≈ 625/s avg (small); lifecycle
  streams higher → aggregate per stream, not per event.
- **LB connection tracking** at 10k long-lived streams → size LB, enable keepalive,
  least-connections balancing.
- **Ephemeral ports / NAT** to providers → connection pooling per provider host,
  HTTP/2 to providers where supported.

### 2.9 Failure scenarios

| Failure | Impact | Handling |
|---|---|---|
| Provider 5xx / 429 before first token | No output yet | Retry transient (max 2, backoff+jitter, respect `Retry-After`) → fallback provider transparently; response header `X-Fallback: true` |
| Provider dies mid-stream | Partial text already sent | Cannot silently switch (client saw text) → `event: error {"retryable":true,"partial_seq":N}`; client restarts or continues with partial prefix; usage = provider-reported/estimated |
| Provider hangs (no TTFT) | Stream stalls | TTFT timeout (e.g., 20–30 s, plan-dependent) → abort, fallback before any output; optional hedge (Section 2.13) |
| Gateway pod crash mid-stream | Connection drop | Client reconnects with `Last-Event-ID` to another pod → buffered events replay; upstream lost → `error: stream_lost` unless durable mode (stream-runner survives) |
| Redis outage | Resume/cancel/fanout degraded | Data plane continues (direct streaming); reconnect gets `reset`; rate limits fall back to per-pod conservative local buckets; cancel falls back to connection close only |
| Slow/stalled client | Memory / blocked writer | Coalescing + bounded queue + write deadline → drop; heartbeat cleans half-open sockets |
| Kafka/usage pipeline down | Billing events delayed | Gateway local disk spool (bounded, e.g., 10 min) + alert; no drops; replay spool |
| Cancel arrives after completion | None | Idempotent no-op (200/202, current status returned) |
| Duplicate usage events | Double billing | `usage_ledger` PK `request_id`, consumer idempotent; fallback attempts tracked separately for provider-cost leak metric |
| Config/model catalog push bad | Wrong routing | Versioned config, validation, canary pod, instant rollback, last-known-good cache |

### 2.10 Security

- **Auth:** high-entropy API keys stored hashed with visible prefix for lookup; scopes
  per key (models, endpoints, max tokens); short-lived tokens for browser SSE via
  backend-for-frontend; WebSocket ticket auth + `Origin` check.
- **Tenant isolation:** stream id reads (reconnect/cancel) require same tenant + key
  scope; stream ids unguessable UUIDs; never let one tenant's `Last-Event-ID` replay
  another's buffer.
- **Data in logs:** prompts/deltas not logged by default; metadata-only structured logs;
  opt-in capture flagged + redacted; no keys in logs/headers dumps.
- **Abuse:** per-key concurrent-stream cap and max stream duration (idle streams cost
  connections); request body caps; signup abuse limits; per-tenant daily token caps.
- **Provider keys:** vault me, gateway ko short-lived lease mile; provider egress
  allowlist; rotate without downtime.
- **Transport:** TLS everywhere, HSTS; no-store on sensitive streams; output
  moderation hook for public-facing apps.
- **Data residency:** deployment allowlist per tenant region (passed to routing, Design 9).

### 2.11 Cost (illustrative unit prices)

```text
Inference: 54M requests/day × (1,000 in + 400 out tokens)
  input  54B tokens → 54,000M × $0.15/1M = $8,100/day
  output 21.6B tokens → 21,600M × $0.60/1M = $12,960/day
  → provider inference ≈ $21,060/day  (≈ 99% of total)
Egress: 54M streams × ~400 events × 200 B ≈ 4.3 TB/day + control ≈ 4.6 TB/day
  × $0.05/GB → 4,600 GB × $0.05 ≈ $230/day
Gateway compute: 18 pods × 2 vCPU × $0.05/vCPU-hr × 24 = $43/day
Redis + Kafka + Postgres + observability ≈ $150–250/day (estimate)
Total ≈ $21.5k/day → gateway infra < 2.5% of spend
```

**Levers:** cancel-on-disconnect stops wasted output tokens (if 5% of streams are
abandoned and aborted early, saving up to 0.05 × $12,960 ≈ $650/day); `max_tokens` caps;
prompt caching; routing to cheaper models (Design 9); avoid hedges by default (each
hedge doubles that request's provider cost).

### 2.12 Scaling decisions

- Stateless gateway pods behind L7 LB; HPA on in-flight streams + event rate (custom
  metrics), not CPU alone (I/O-bound).
- Per-provider **bulkheads**: semaphores/concurrency caps per deployment so one slow
  provider cannot exhaust pod memory/connections.
- Separate WebSocket tier from SSE tier (different connection lifecycle, scaling knobs).
- Redis Cluster sharded by `stream_id`; rate limits keyed by API key (no cross-slot
  multi-key ops).
- Usage ledger: day partitions + hourly rollups; raw partitions to cold storage after
  90 days; dashboards query rollups, never raw.
- Multi-region: users → nearest gateway region; provider endpoints per region; usage
  events tagged by region, aggregated globally. Stream resume is region-local (reconnect
  same region via geo-DNS/anycast session stickiness at LB).
- Graceful deploys: drain mode — stop accepting new streams, let existing finish up to
  termination grace (e.g., 120 s), then hand off / abort with `error: retryable`.

### 2.13 Tradeoffs

| Decision | Chosen | Alternative | Why / cost |
|---|---|---|---|
| Default transport | **SSE** | WebSocket | Simple, HTTP/2, built-in reconnect + `Last-Event-ID`; one-way only — WebSocket for voice/bidirectional agents |
| Upstream ownership | Gateway pod (detached grace window) | Durable stream-runner via Redis Streams | Simple, no per-token Redis writes on default path; crash = stream lost; durable mode opt-in for long/expensive streams |
| Client backpressure | Coalesce deltas + bounded queue + drop | Buffer unbounded | Bounded memory, upstream never stalls; slow client gets resume |
| Cancel policy | Grace 3 s then abort upstream | Immediate abort / never abort | Survives network blips; saves output cost vs never abort; brief overlap cost |
| Pre-first-token failure | Retry then fallback provider | Fail fast | Better UX; fallback may change style/quality — surface via header/metric |
| Post-first-token failure | Error event, no silent switch | Transparent switch | Silent switch mixes two models' outputs = corruption; honesty wins |
| Hedged requests | Opt-in only | Always hedge p95 | Cuts tail TTFT; doubles cost; provider load |
| Usage on abort | Estimate + reconcile | Ignore aborted usage | Billing accuracy; estimates flagged and reconciled |
| Rate limit store | Redis central | Per-pod local | Global accuracy; Redis outage degrades to local conservative buckets |

### 2.14 Interview discussion points

- "Client disconnect ke baad generation chalu rakhoge ya turant abort?" — grace window,
  cost vs resume UX, mobile network reality.
- "Partial output ke baad provider fail ho gaya — kya karoge?" — no silent fallback;
  error event semantics; client retry contract.
- "Billing accurate kaise rakhoge with retries + cancellations + estimates?" —
  request_id idempotency, provider usage as source of truth, reconciliation.
- "Streaming production me kaun todta hai?" — buffering proxies, gzip, idle timeouts,
  CDN, HTTP/1.1 connection caps; contract test through real edge.
- "500k events/s par kya bottleneck hoga?" — serialization CPU, egress, LB connection
  tracking, provider quota; per-token Redis dependency avoid karo.
- "SSE vs WebSocket kab?" — one-way tokens = SSE; bidirectional/voice/binary =
  WebSocket; both behind same canonical event schema.
- "Cross-pod resume kaise?" — ring buffer + ownership lease + reset semantics;
  durable runner mode ka cost.
- "Gateway infrastructure cost kitna hai relative to inference?" — ~2%; optimization
  effort inference pe lagao (cancel, routing, caching).

---

## 3. Design 4 — Document Ingestion Pipeline

**Interview prompt:** "Design a pipeline jo enterprise documents (PDF, DOCX, HTML, CSV)
ko connectors se ingest karke chunk, embed aur index kare — with status tracking."

### 3.1 Requirements & assumptions

- **Functional:** sources = presigned uploads, object-store sync, SaaS connectors
  (Drive/SharePoint/Confluence-style), webhook + scheduled delta sync; parse PDF/DOCX/
  HTML/CSV/MD; OCR for scanned pages; parent-child chunking; batched embeddings;
  vector + BM25 + metadata index; delete; reprocess on pipeline/model change; status
  API + webhooks; priority classes (interactive / connector / bulk).
- **Non-functional:** 2M active docs, 100k new/modified versions/day steady state,
  peak 6 docs/s; full re-embed of whole corpus must complete in days without downtime;
  status accuracy: `ready` = 100% chunks searchable; p95 interactive 20-page doc
  ready-to-query < 60 s (target; OCR pages may exceed); at-least-once processing with
  idempotent stages; no partial document visible to retrieval.
- **Assumptions:** avg doc = 20 pages ≈ 15k tokens, 0.5 MB file; ~15% pages need OCR;
  chunk = 500 tokens with ~10% overlap → ~450 effective tokens/chunk; embedding
  1536-dim float32; embedding throughput budget 100k tokens/s; one tenant may be 40%
  of volume (noisy neighbour risk).

### 3.2 Capacity estimation

```text
Corpus: 2M docs × 15k tokens = 30B tokens; raw objects 2M × 0.5 MB = 1 TB
Chunks: 30B ÷ 450 tok ≈ 67M child chunks (parent-child: ~8 parents/doc)
Vectors: 67M × 1536 × 4 B = 411 GB raw; HNSW + overhead ×2.5 ≈ 1.03 TB per replica
         ×2 replicas ≈ 2.05 TB RAM → sharded vector store (e.g., 16 shards × ~128 GB)
Steady state: 100k versions/day = 1.16/s avg, 6/s peak
  tokens/day = 100k × 15k = 1.5B → avg 17.4k tok/s; peak 6 × 15k = 90k tok/s
  → provision 100k embed tok/s (batch API or GPU pool)
  chunks/day = 3.3M → vectors/day = 3.3M × 6,144 B ≈ 20.5 GB/day
  pages/day = 2M → 23 pages/s avg, peak ~120/s; OCR 15% → 3.5 pages/s avg
  OCR cost: ~2 CPU-s/page → ~7 worker-CPU avg, burst ~30 (isolated pool)
Full re-embed (model change): 30B ÷ 100k tok/s = 300,000 s ≈ 3.5 days sustained
Messages: ~5 stage msgs/doc × 100k = 500k/day ≈ 5.8/s avg — tiny
Status API: 10k concurrent uploads polling every 5 s = 2k reads/s → webhooks + SSE
         push preferred; read replicas / cached status for polling
```

### 3.3 High-level architecture

```mermaid
flowchart TB
    subgraph Sources
        UP["Upload UI / API"]
        CON["Connectors<br/>(drive, wiki, object store)"]
    end
    UP --> API["Ingest API<br/>(auth, idempotency, 202 + job)"]
    CON --> API
    API --> OBJ[("Object store<br/>raw + parsed per version")]
    API --> PG[("Postgres metadata<br/>documents, versions, jobs, chunks")]
    API --> Q["Priority queues<br/>interactive | connector | bulk"]
    Q --> DISP["Dispatcher + lease manager"]
    DISP --> PAR["Parse workers<br/>(sandboxed, per-format)"]
    PAR -->|"scanned pages"| OCR["OCR pool"]
    OCR --> PAR
    PAR --> CHK["Chunker<br/>(parent-child)"]
    CHK --> EMB["Embedding workers<br/>(batched, cache)"]
    EMB --> EP["Embedding API / GPU pool"]
    EMB --> IDX["Indexer<br/>(atomic version swap)"]
    IDX --> VDB[("Vector store shards<br/>+ BM25 + chunk meta")]
    IDX --> PG
    IDX --> ST["Status + webhook service"]
    ST --> PG
    Q -.->|"max retries exceeded"| DLQ["DLQ + redrive tooling"]
    RP["Reprocess controller<br/>(model/chunker registry)"] --> Q
```

**Diagram kya batata hai:** ingestion do planes me hai — **control/API plane** (Ingest
API docs + versions + jobs likhta hai, object store me file rakhta hai, priority queue
me job daalta hai) aur **data plane** (dispatcher → parse/OCR → chunk → embed → index,
har stage checkpointed). Indexer hi `documents.active_version_id` swap karta hai — yahi
"partial document kabhi visible nahi hota" guarantee ka point hai. Failures 5 retries ke
baad DLQ me jaate hain; reprocess controller model registry change par bulk queue me
re-embed jobs bharta hai. Status service Postgres se status padhta hai aur webhooks
bhejta hai.

**Components explained:**

- **Ingest API** — validates, dedupe by content hash, creates `document_versions` +
  `ingest_jobs` (outbox pattern: job row + queue publish), presigned URL issue.
- **Object store** — immutable keys per version: `raw/{tenant}/{doc}/{ver}/original`,
  `parsed/{ver}/blocks.json`; lifecycle rules; SSE-KMS.
- **Priority queues** — 3 classes; bulk workers unreserved/preemptible capacity me
  chalte hain taaki interactive kabhi starve na ho.
- **Parse workers / OCR pool** — untrusted file parsing sandbox me; OCR sirf un pages
  pe jinka text layer missing/hidden hai.
- **Chunker + embedding workers** — parent-child chunks, content-hash embedding cache,
  batch size latency-class ke hisaab se.
- **Indexer** — chunks + vectors + BM25 terms ek version ke andar write karta hai;
  verify (chunk count, embedding count) ke baad atomic pointer swap.
- **DLQ + reprocess controller** — poison docs isolate; model change = new index build.

### 3.4 Low-level components

- **Job state machine (per version):** `queued → parsing → chunking → embedding →
  indexing → ready | failed`, aur `deleted`. Har stage `ingest_jobs` row hai with
  `idempotency_key = "{version_id}:{stage}:{input_fingerprint}"` (fingerprint =
  content_sha256 for parse, pipeline_version for chunk, embedding_model for embed).
  Stage retry pe pichhle done stages skip — **resume, not restart**.
- **Connectors:** per-source pollers with delta tokens/cursors, rate-limited, one active
  lease per connector (distributed lock) to avoid duplicate polling; external id mapped
  to `(tenant_id, source, source_ref)`; delete events → tombstone job. Connector token
  expiry → connector `paused` + tenant admin alert.
- **Dedup & versioning:** exact dedupe by sha256 (same content + pipeline + model →
  no-op); same doc new content → new `version_no`; `UNIQUE (doc_id, content_sha256,
  pipeline_version, embedding_model)`. **Activation rule:** version activate sirf tab
  jab woh latest created version ho (compare-and-set on `version_no`) — purana slow
  job naye version ko overwrite nahi kar sakta.
- **Parse workers:** type detect magic bytes se (extension se nahi); encrypted PDFs →
  `error_code=password_protected`; tables → structured markdown-like blocks; headings/
  page numbers/section path metadata; limits: max pages/file size, decompression-bomb
  guards, per-job timeout → subprocess/container kill. Sandbox: no network, read-only
  rootfs, CPU/memory caps (PDF parsers CVE-prone hain).
- **Chunker:** recursive + sentence-aware with overlap; tables intact; each child chunk
  me `heading_path, page_from, page_to, token_count, lang`; `chunker_version` stored.
- **Embedding workers:** token-budgeted batches (interactive small batches for latency,
  bulk large batches for throughput); embedding cache `sha256(model, text) → vector`
  (unchanged chunks reprocess pe skip — massive savings); 429/timeout → backoff, retry
  batch; dims/model validated against registry.
- **Indexer + atomic swap:** write chunks rows + vectors + BM25 entries for version;
  verify counts; transaction: `UPDATE documents SET active_version_id = $v, status =
  'ready' WHERE id = $d AND active_version_lock ...` (optimistic on latest version);
  retrieval filters `version_id = documents.active_version_id` (or alias for model
  changes). Old version GC after grace window (rollback safety).
- **Model-change reprocess (dual index):** new embedding model → create index_v2
  (new collection/table alias); reprocess controller enumerates versions → bulk jobs
  (chunk-level cache hit only if text unchanged AND model same; model changed → re-embed
  all chunks); shadow eval on golden retrieval set; alias swap (`active_index = v2`);
  old index dropped after grace. Zero downtime, 3.5 days background compute.
- **DLQ & poison pills:** max 5 receives → DLQ with error code + last stage; redrive
  tool (bulk re-enqueue); poison detection: same content fails on 2 different workers →
  quarantine (no infinite retry). Alerts on DLQ depth, stage lag, error-rate by code.
- **Webhooks & events:** `document.ingested`, `document.failed`, `document.deleted`,
  `version.activated`; HMAC-signed, retries with backoff, per-tenant DLQ.
- **Delete path:** tombstone (`status=deleted`) → `delete` jobs purge chunks, vectors,
  BM25, parsed artifacts, raw object (policy-dependent retention) → purge confirmation
  recorded for compliance (GDPR-style erasure).

### 3.5 Database design

```sql
CREATE TABLE documents (
  id uuid PRIMARY KEY,
  tenant_id uuid NOT NULL,
  source text NOT NULL,                 -- upload | drive | wiki | ...
  source_ref text,
  title text,
  active_version_id uuid,
  status text NOT NULL,                 -- pending | processing | ready | failed | deleted
  updated_at timestamptz NOT NULL,
  UNIQUE (tenant_id, source, source_ref)
);

CREATE TABLE document_versions (
  id uuid PRIMARY KEY,
  doc_id uuid NOT NULL REFERENCES documents(id),
  version_no int NOT NULL,
  content_sha256 bytea NOT NULL,
  object_key text NOT NULL,
  byte_size bigint NOT NULL,
  page_count int,
  pipeline_version text NOT NULL,
  embedding_model text NOT NULL,
  status text NOT NULL,                 -- queued | parsing | chunking | embedding | indexing | ready | failed
  error_code text,
  created_at timestamptz NOT NULL,
  UNIQUE (doc_id, content_sha256, pipeline_version, embedding_model)
);

CREATE TABLE ingest_jobs (
  id uuid PRIMARY KEY,
  version_id uuid NOT NULL REFERENCES document_versions(id),
  stage text NOT NULL,                  -- parse | chunk | embed | index | delete
  priority smallint NOT NULL,           -- 0 interactive, 5 connector, 9 bulk
  status text NOT NULL,                 -- queued | running | done | failed | dlq
  attempts int NOT NULL DEFAULT 0,
  idempotency_key text NOT NULL UNIQUE,
  lease_until timestamptz,
  updated_at timestamptz NOT NULL
);

CREATE TABLE chunks (
  id uuid PRIMARY KEY,
  version_id uuid NOT NULL,
  parent_id uuid,
  seq_no int NOT NULL,
  content text NOT NULL,
  token_count int NOT NULL,
  page_from int, page_to int,
  meta jsonb NOT NULL,                  -- heading path, table flag, lang
  content_sha256 bytea NOT NULL
);
CREATE INDEX ON chunks (version_id, seq_no);

CREATE TABLE chunk_embeddings (
  chunk_id uuid NOT NULL,
  model text NOT NULL,
  embedding vector(1536) NOT NULL,
  PRIMARY KEY (chunk_id, model)
);
-- At 67M+ vectors: dedicated/sharded vector store; metadata stays in Postgres
```

### 3.6 API examples

```http
POST /v1/documents/upload-url
Idempotency-Key: 2f8c...
{"filename":"handbook.pdf","content_type":"application/pdf","size_bytes":5242880}
→ 200 {"document_id":"doc_...","upload_url":"https://storage.example.com/...","expires_in":900}

POST /v1/documents
Idempotency-Key: 2f8c...
{"document_id":"doc_...","title":"Employee Handbook","priority":"interactive"}
→ 202 {"version_id":"ver_...","job_id":"job_...","status_url":"/v1/documents/doc_.../status"}

GET /v1/documents/doc_.../status
→ 200 {
  "status": "processing",
  "active_version": 3,
  "version": {"id":"ver_...","version_no":4,"status":"embedding"},
  "stages": {"parse":"done","chunk":"done","embed":{"done":28,"total":33},"index":"pending"},
  "eta_s": 18
}

POST /v1/documents/doc_.../reprocess
{"embedding_model":"embed-v2","chunker_version":"rc-2","priority":"bulk"}
→ 202 {"job_id":"job_..."}

DELETE /v1/documents/doc_...
→ 202 {"status":"deleting"}

POST /v1/webhooks {"url":"https://tenant.example.com/hooks/ingest","events":["document.ingested","document.failed"]}
```

Queue message (internal):

```json
{"job_id":"job_01J...","version_id":"ver_01J...","stage":"embed","priority":0,
 "idempotency_key":"ver_01J...:embed:embed-v1:batch-2","attempt":1,"lease_until":"2026-12-18T10:01:00Z"}
```

### 3.7 Data flow

1. **Interactive upload:** `upload-url` → client PUTs directly to object store → `POST
   /v1/documents` registers version + parse job (priority 0) → 202. Dispatcher leases
   parse job → sandbox parser (+OCR pool if needed) → `blocks.json` to object store →
   chunk job → chunk rows + embed batches → index job → verify → atomic activate →
   webhook + status `ready`. Typical 20-page text PDF: parse ~2–5 s, embed ~2–5 s,
   index ~1–2 s → well under 60 s target.
2. **Connector sync:** poller reads delta → for each change: hash → unchanged skip →
   new version + job (priority 5); deletes → tombstone + delete job.
3. **Failure & retry:** any stage throws → job retry with backoff (attempts++),
   `lease_until` expiry on worker crash → redelivery; 5 attempts → DLQ + version
   `failed` + `error_code`; UI shows "Parsing failed: password-protected PDF".
4. **Model change:** admin registers `embed-v2` → dual index created → reprocess
   controller fans out bulk embed jobs (throttled to ≤ 70% embedding quota, leaving
   headroom for interactive) → shadow eval → alias swap → GC old index.
5. **Delete:** tombstone → delete job purges derived data across stores → confirmation.

### 3.8 Bottlenecks

- **Embedding throughput/quota** — 100k tok/s needed; peak 90k tok/s interactive +
  connector; bulk reprocess must be throttled (token bucket at 70% quota) else
  interactive starves.
- **OCR CPU** — 2 CPU-s/page; isolated pool + autoscale on OCR queue depth; only
  pages without text layer.
- **Vector index build during bulk** — random HNSW inserts during 3.5-day reprocess hit
  latency; build per-shard offline / bulk-load, then swap alias.
- **Postgres writes** — 3.3M chunks/day + 411 GB+ vectors: batch inserts (COPY),
  partition `chunks` by tenant hash at scale; keep vectors out of Postgres beyond
  ~10–50M vectors per node (benchmark).
- **Dispatch/queue fairness** — one giant tenant's backfill can flood queue →
  per-tenant concurrency quotas + weighted fair scheduling; bulk preemptible.
- **Status polling** — 2k reads/s of same rows → cache + push (SSE/webhooks) +
  read replicas.
- **Connector API rate limits** — pollers per source throttled; delta sync with
  cursors, not full scans.

### 3.9 Failure scenarios

| Failure | Handling |
|---|---|
| Worker crash mid-parse or mid-embed | Lease expiry → redelivery; completed batches idempotently skipped (`ON CONFLICT DO NOTHING` on chunk/embedding keys); resume from failed stage |
| Poison PDF crashes parser | Fails on 2 workers → quarantine + `error_code=parse_failed`; DLQ; doc stays on old active version (if any); alert |
| OCR down | OCR stage retries with backoff; job stays `ocr_pending`; if page limit timeout → fail with code; interactive docs with text layer unaffected |
| Duplicate queue delivery | `idempotency_key` unique + upserts → one logical execution |
| Out-of-order versions (v5 finishes before v4) | Activation compare-and-set on latest `version_no`; v4 result stored but not activated |
| Indexer crashes after half writes | Version-scoped rows invisible until pointer swap; swap single transaction |
| Concurrent connector sync + manual upload | Both create versions by content hash; whichever is latest wins; UI shows active version |
| Embedding provider 429 / outage | Backoff + retry; breaker → fallback embedding deployment (same model/version only — vectors must be compatible); bulk paused first |
| Queue outage | API writes job rows in same transaction (outbox), publisher relays when queue returns; 202 still returned |
| Webhook endpoint down | Signed retries with backoff → tenant webhook DLQ; status API remains source of truth |
| Delete vs re-add race | Tombstone + latest-version CAS; re-add = new version after tombstone; delete job idempotent |
| Disk/object store full | Ingest API rejects with 507/503 early; alarms on object-store and queue depth |

### 3.10 Security

- **Untrusted file parsing** = sandboxed parser containers (no network, read-only FS,
  memory/CPU/PID limits, seccomp-style syscall filtering where available, hard timeout);
  size/page caps; antivirus scan before parse.
- **Tenant isolation:** object keys prefixed by tenant; Postgres row-level filtering /
  mandatory `tenant_id` predicates; vector store server-side tenant filter + metadata
  ACLs; retrieval never trusts client-supplied tenant.
- **Presigned URLs:** short TTL (≤ 15 min), content-type + size conditions, single key.
- **Connector credentials:** OAuth refresh tokens in secret manager, not DB plaintext;
  least-privilege scopes (read-only); per-tenant credentials; revocation on uninstall.
- **Encryption:** TLS in transit, SSE-KMS at rest; optional per-tenant data key for
  raw objects.
- **Logs/traces:** doc/version ids, not content; PII-aware error messages.
- **Audit & erasure:** who uploaded/reprocessed/deleted; delete purge proof across
  chunks, vectors, BM25, objects, and caches within retention SLA.
- **Downstream injection:** ingested content is untrusted when later fed to LLMs
  ([AI security](../production-ai/ai-security.md)).

### 3.11 Cost (illustrative unit prices)

```text
Embeddings: 1.5B tok/day × $0.10/1M = $150/day
OCR: 100k docs × 20 pages × 15% = 300k pages/day × $1.50/1k pages = $450/day
Vector memory: 67M × 6,144 B = 411 GB raw × 2.5 overhead ≈ 1.03 TB
  × 2 replicas ≈ 2.05 TB ≈ 2,100 GB × $12/GB-RAM-month ≈ $25,200/month ≈ $840/day
Object storage: ~3 TB (raw + few versions + parsed) × $0.02/GB-mo ≈ $61/mo ≈ $2/day
Postgres metadata ~200 GB + IOPS ≈ $300/mo ≈ $10/day; compute ~$40/day
Total ≈ $1,490/day  → vector memory is the biggest lever after OCR
```

**Levers:** embedding cache on reprocess (only changed chunks re-embed — small edits
skip most of the doc); int8/binary quantization + rescoring (memory ÷ ~4, recall
validate on golden set); lower-dimension model if eval allows; OCR only where text layer
missing; tier cold tenants to lower-cost storage; don't store duplicate parent text in
vector DB; single replica for cold data.

### 3.12 Scaling decisions

- Separate worker pools per stage + latency class (parse, OCR, embed, index, delete);
  autoscale on queue depth/lag per stage; bulk pool spot/preemptible.
- Dispatcher leases via queue visibility timeout + heartbeat extension for long OCR;
  `SELECT ... FOR UPDATE SKIP LOCKED` agar Postgres-backed queue ho.
- Vector store sharded by tenant hash; replicas for query QPS; alias-based index swap.
- Postgres: partition `chunks`/`chunk_embeddings` by tenant hash when > single-node;
  status read replicas; archive `ingest_jobs` done rows after 30 days.
- Connectors partitioned by source account with leasing; global connector token bucket.
- Reprocess throttling: token bucket at 70% of embed quota; pause/resume control;
  progress dashboard (versions done/total, ETA).
- Backpressure: queue depth high → dispatcher stops leasing bulk jobs; interactive
  reserved concurrency.

### 3.13 Tradeoffs

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Sync vs async ingestion | Async 202 + status/webhooks | Sync request | Parsing/OCR/embedding seconds–minutes; retries need durability |
| Visibility of in-progress version | Atomic pointer swap | In-place update | Retrieval kabhi partial doc na dekhe; rollback possible |
| Model-change migration | Dual index + alias swap | In-place re-embed | Zero downtime, shadow eval, rollback; 2× storage during migration |
| Reprocess granularity | Chunk-level embedding cache | Full doc re-embed | Chunk-level saves cost on small edits; chunk alignment code chahiye |
| OCR strategy | On-demand (missing text layer) | Always OCR | 85% pages already have text; cost/latency save |
| Vector store at 67M+ vectors | Sharded vector DB | Single Postgres pgvector | RAM + index build time; pgvector great till tens of millions |
| Queue semantics | At-least-once + idempotent stages | Exactly-once | Practical; idempotency keys unique constraint se |
| File storage | Object store + immutable versions | DB blobs | Cheap, presigned direct upload, versioning |

### 3.14 Interview discussion points

- "Kaise pata karega document fully ingested hai before query?" — version-scoped writes
  + verified count + atomic `active_version` swap.
- "Ek 1 GB scanned PDF aaya — kya hoga?" — page/size caps, OCR pool, chunked parse,
  timeout + error code, DLQ/quarantine path.
- "Model change pe 30B tokens re-embed karna hai — plan?" — dual index, throttle,
  chunk cache, shard build, shadow eval, alias swap, 3.5-day math.
- "Connector sync duplicate events bhej raha hai — idempotency?" — content hash +
  unique constraints + stage keys + lease.
- "Noisy tenant bulk backfill chala raha hai — interactive users?" — priority queues,
  reserved capacity, per-tenant quotas, 70% quota cap.
- "Delete request aaya — kahan-kahan se data jaana chahiye?" — chunks, vectors, BM25,
  parsed artifacts, raw objects, embedding cache, caches; purge proof.
- "PDF parser exploit ho sakta hai?" — sandbox, no network, limits, AV scan.

---

## 4. Design 5 — AI Research Agent Platform

**Interview prompt:** "Design a platform jahan user research task deta hai aur agents
web search, page browsing aur code execution karke cited report banate hain — with
budget caps, sandboxing aur human review."

### 4.1 Requirements & assumptions

- **Functional:** task submission API (goal, budget, tools, output format, reviewers);
  async orchestration graph: plan → search → select sources → fetch/browse → extract/
  analyze → sandbox code/data work → synthesize → report with citations → **human
  review gate** → publish/export; checkpoint/resume; hard budget caps per task +
  tenant; per-workspace tool allowlists; audit trail of every step; progress streaming;
  cancel; source snapshots (links rot nahi hone chahiye).
- **Non-functional:** 5,000 tasks/day avg, peak 200 concurrent runs; avg run 8 min
  (draft), human review wait separate; API 99.9%; gateway p95 task-accept < 300 ms;
  budget overrun = 0 (hard cap, no "almost"); worker crash still completes task from
  checkpoint; every final claim traceable to a stored source snapshot; untrusted web
  content se koi unapproved side effect nahi.
- **Assumptions:** avg task = 30 model calls, 20 searches, 15 page fetches, 5 sandbox
  execs (10 s each), 250k input / 7.5k output tokens total; blended model price
  $1.00/1M in, $4.00/1M out (illustrative, stronger reasoning model than Design 1);
  search API $0.005/query (illustrative); review required for external publish; code
  execution sandboxed with network disabled by default.

### 4.2 Capacity estimation

```text
Tasks: 5,000/day avg; duration 8 min → avg concurrency = 5,000 × 8 / 1,440 ≈ 28
       peak ×4 → ~110; design for 200 concurrent runs (burst headroom)
Steps: 30 LLM calls + 40 tool calls per task → 150k LLM calls/day + 200k tool calls/day
       peak: 200 runs × ~1 in-flight step ≈ 200 concurrent LLM/tool calls
Tokens/day: 5,000 × (250k in + 7.5k out) = 1.25B in + 37.5M out
       avg ≈ 14.5k tok/s in, 435 tok/s out; peak ×4 → ~58k in tok/s
Checkpoints: 30/task × 5,000 = 150k/day × ~20 KB = 3 GB/day (partitioned)
Fetched artifacts: 15 pages × 100 KB = 1.5 MB/task → 7.5 GB/day; 90-day snapshots ≈ 675 GB
Sandbox: 5,000 × 5 × 10 s = 250k exec-s/day → 2.9 execs/s avg, 10 s each
       → ~29 concurrent sandboxes avg; peak 100–150 → warm pool + microVM autoscale
Reports: 5,000 × 50 KB = 250 MB/day
Audit/trace events: 5,000 × ~100 events = 500k/day ≈ 5.8/s — small
```

### 4.3 High-level architecture

```mermaid
flowchart TB
    U["User / App"] --> API["Task API<br/>(submit, status SSE, approve, cancel)"]
    API --> PG[("Postgres<br/>tasks, runs, checkpoints,<br/>tool_calls, approvals, audit")]
    API --> Q["Run queue"]
    Q --> ORC["Orchestrator workers<br/>(graph runtime: plan, search,<br/>fetch, analyze, synthesize)"]
    ORC <--> PG
    ORC <--> OBJ[("Object store<br/>page snapshots, report drafts,<br/>sandbox artifacts")]
    ORC --> TG["Tool gateway<br/>(policy, allowlist, budget, audit)"]
    TG --> SRCH["Search provider /<br/>internal index"]
    TG --> FETCH["Fetch proxy<br/>(SSRF guard, extractor)"]
    TG --> SBX["Sandbox service<br/>(microVM pool, no network)"]
    ORC --> MG["Model gateway<br/>(routing, fallback, usage)"]
    MG --> LLM["LLM providers"]
    ORC --> REP["Report generator<br/>(citations, export)"]
    REP --> OBJ
    REP --> REV["Human review gate<br/>(approval UI/API)"]
    REV -->|"approved"| PUB["Publish / export / webhook"]
    ORC -.-> AUD[("Append-only audit log<br/>+ trace store")]
    TG -.-> AUD
```

**Diagram kya batata hai:** task API sirf durable state (Postgres) + queue me kaam
daalta hai; orchestrator worker run ko lease karke graph nodes execute karta hai, har
super-step ke baad checkpoint Postgres me likhta hai (bada state object store me, DB me
reference). Har tool call **tool gateway** se guzarta hai — policy allowlist, budget
debit, sanitization, audit sab ek jagah. Web content fetch proxy se aata hai (SSRF
guards), code sandbox microVM pool me chalta hai (no network), aur report banne ke baad
**human review gate** pe run park hota hai — koi worker block nahi rehta, approval event
par resume hota hai.

**Components explained:**

- **Task API** — idempotent submit, budget validation vs tenant quota, SSE progress,
  approval/cancel endpoints.
- **Orchestrator worker** — typed-state graph runtime; node-level budgets; checkpoint
  per super-step; lease + fencing so ek run pe ek hi active worker.
- **Tool gateway** — single choke point: allowlist check → arg validation → budget
  reservation → adapter call → sanitize/truncate → audit; caching (search/fetch TTL).
- **Fetch proxy** — DNS resolve + private/link-local/metadata IP block, redirect
  re-validation, content-type allowlist, size/time caps, HTML → clean markdown.
- **Sandbox service** — pre-warmed microVMs, ephemeral, no credentials, CPU/mem/wall
  caps, artifacts via object store.
- **Review gate** — run `waiting_review` state me park, reviewer approve/edit/reject.

### 4.4 Low-level components

- **Graph state (typed, checkpointed):** `goal, plan[], queries[], sources[],
  evidence[], code_results[], draft, budget{...}, flags[]`; large blobs (page text,
  code outputs) object store me, state me refs.
- **Nodes:**
  - `plan` — LLM structured JSON output (schema-validated): sub-questions, search
    queries, source count target, outline.
  - `search` — parallel queries (bounded, e.g., 5 per round), dedupe URLs, cache by
    normalized query (TTL 24 h).
  - `select_sources` — rank by relevance/authority/recency; drop low-quality/blocked
    domains.
  - `fetch` — parallel with per-fetch timeout (e.g., 10 s), robots.txt respect,
    snapshot store (HTML + extracted text + fetched_at).
  - `extract` — per-source structured notes with citations (quote + URL + char offset).
  - `analyze_code` (optional) — generate Python, execute in sandbox, capture stdout/
    tables/charts; iterate ≤ N times.
  - `synthesize` — evidence sufficiency check → either more research (loop, capped)
    or report.
  - `write_report` — markdown/JSON sections with inline citations; citation verifier
    checks every cited source id exists in evidence.
  - `review_gate` — interrupt: park run, create `approvals` row, send notification.
  - `finalize` — export (PDF/MD/DOCX), publish, webhook tenant.
- **Loop & termination caps (hard, enforced outside model):** max steps (e.g., 40),
  max tool calls (e.g., 80), max wall clock (e.g., 20 min), max cost (task budget),
  max plan revisions (e.g., 3). Budget 80% pe planner ko "wrap-up" instruction milta
  hai; 100% pe hard stop + partial report + status `budget_exhausted`.
- **Budget manager:** values: `spent_micros`, `reserved_micros`. Har LLM/tool call se
  pehle `reserve(max_cost)` atomically (Postgres `UPDATE ... WHERE spent + reserved +
  $x <= cap` ya Redis Lua), call ke baad actual se settle. Parallel tool calls bhi
  overshoot nahi kar sakte. Tenant monthly budget + per-user daily budget; 429/402
  early reject if tenant quota exhausted.
- **Checkpoint/resume:** checkpoint = `(run_id, step_no, node, state, next)`.
  Worker holds lease (`runs.lease_until`, heartbeat every 15 s); crash → lease expiry
  → new worker latest checkpoint load karke next node se continue. Side-effectful
  nodes (publish, external write) idempotency key `run_id:step_no:action` se.
- **Sandbox service:** pool of microVMs (Firecracker/Kata-style isolation; user-space
  kernel container minimum); claim → copy code + input files → run with timeout
  (e.g., 30 s), 1 vCPU, 512 MB, PID cap, read-only root + small tmpfs → collect stdout
  (size cap) + artifacts → destroy VM (never reuse across tenants). Network: default
  off; agar on chahiye to per-task egress proxy allowlist (package registries only).
  Pre-installed package set only (no runtime pip install internet).
- **Human review gate:** report draft + citations list + auto-flags (unsupported
  claims, low source count, budget exhausted, sensitive domain) reviewer ko; actions
  approve / approve-with-edits / reject-with-reason; approval row records reviewer;
  edit diff versioned; expiry (e.g., 72 h) → task `needs_changes`/cancelled policy.
- **Audit trail:** append-only `audit_log` (`prev_hash` chain per tenant); tool args/
  results hashed + redacted copies; source snapshots immutable (WORM bucket/object-lock
  style) so evidence reproducible; trace spans per node/LLM/tool with request ids.
- **Report generator:** outline → sections; each claim ke saath citation ids; sources
  appendix (URL, title, fetched_at, snapshot ref); exports worker; template versions
  pinned.
- **Evaluation & observability (platform):** per-task outcome (approved without edits,
  edits needed, rejected), step count, cost, tool error rate, budget-exhaustion rate,
  citation validity rate; weekly golden research tasks; model/prompt/graph versions
  pinned per run for reproducibility.

### 4.5 Database design

```sql
CREATE TABLE tasks (
  id uuid PRIMARY KEY, tenant_id uuid NOT NULL, created_by uuid NOT NULL,
  goal text NOT NULL, output_spec jsonb NOT NULL,
  status text NOT NULL,                 -- queued | running | waiting_review | completed
                                        -- | failed | cancelled | budget_exhausted
  budget_limit_micros bigint NOT NULL,
  spent_micros bigint NOT NULL DEFAULT 0,
  reserved_micros bigint NOT NULL DEFAULT 0,
  graph_version text NOT NULL, model_policy text NOT NULL,
  created_at timestamptz NOT NULL, finished_at timestamptz
);

CREATE TABLE runs (
  id uuid PRIMARY KEY, task_id uuid NOT NULL REFERENCES tasks(id),
  attempt int NOT NULL, status text NOT NULL,
  lease_owner text, lease_epoch bigint NOT NULL DEFAULT 0, lease_until timestamptz,
  started_at timestamptz NOT NULL, ended_at timestamptz
);

CREATE TABLE checkpoints (
  run_id uuid NOT NULL, step_no int NOT NULL, node text NOT NULL,
  state jsonb NOT NULL, state_blob_key text,
  created_at timestamptz NOT NULL, PRIMARY KEY (run_id, step_no)
);

CREATE TABLE tool_calls (
  id uuid PRIMARY KEY, run_id uuid NOT NULL, step_no int NOT NULL,
  tool text NOT NULL, args_hash bytea NOT NULL, args_redacted jsonb,
  status text NOT NULL, cost_micros bigint NOT NULL DEFAULT 0,
  latency_ms int, result_ref text, created_at timestamptz NOT NULL
);

CREATE TABLE approvals (
  id uuid PRIMARY KEY, task_id uuid NOT NULL, run_id uuid NOT NULL, step_no int NOT NULL,
  kind text NOT NULL, payload_ref text NOT NULL,
  status text NOT NULL,                 -- pending | approved | rejected | expired
  reviewer_id uuid, decided_at timestamptz, expires_at timestamptz,
  created_at timestamptz NOT NULL
);

CREATE TABLE audit_log (
  id bigserial PRIMARY KEY, tenant_id uuid NOT NULL, task_id uuid, run_id uuid,
  actor text NOT NULL, action text NOT NULL, detail jsonb,
  prev_hash bytea, hash bytea, created_at timestamptz NOT NULL
);

CREATE TABLE workspace_tool_policies (
  workspace_id uuid NOT NULL, tool text NOT NULL,
  mode text NOT NULL,                   -- allowed | approval_required | denied
  PRIMARY KEY (workspace_id, tool)
);
```

### 4.6 API examples

```http
POST /v1/research/tasks
Idempotency-Key: 7c1e9a...
Content-Type: application/json

{
  "goal": "Compare top 5 open-source vector databases on filtering, replication and ops cost. Cite sources.",
  "budget": {"max_usd": 3.00, "max_minutes": 20, "max_steps": 40},
  "tools": ["web_search", "fetch_page", "python_sandbox"],
  "review": {"required": true, "reviewers": ["user_123"], "expires_in_hours": 72},
  "output": {"format": "markdown", "min_sources": 8}
}

→ 202 {"task_id":"task_01J...","status":"queued","status_url":"/v1/research/tasks/task_01J.../events"}
```

Progress stream (`GET /v1/research/tasks/task_01J.../events`, SSE):

```text
event: progress
data: {"step":7,"node":"fetch_page","detail":"12/15 sources fetched","spent_usd":0.41,"budget_usd":3.00}

event: budget_warning
data: {"spent_usd":2.42,"budget_usd":3.00,"action":"wrap_up_requested"}

event: approval_required
data: {"approval_id":"apr_01J...","reason":"Publish report externally","expires_at":"2026-12-21T10:00:00Z"}

event: completed
data: {"task_id":"task_01J...","report_url":"/v1/research/tasks/task_01J.../report","sources":14,"cost_usd":0.87}
```

```http
POST /v1/approvals/apr_01J.../decision
{"decision":"approve","note":"Fix chart label in section 3"}

POST /v1/research/tasks/task_01J.../cancel
→ 202 {"status":"cancelling"}          # cooperative: checked at every node boundary
```

### 4.7 Data flow

1. Submit: validate goal/budget/tools against workspace policy + tenant quota → insert
   `task` + `run` (`queued`) → enqueue → 202.
2. Worker leases run (epoch++), loads latest checkpoint or initializes state.
3. `plan` → structured plan validated; budget reservation for next step.
4. Research loop: `search` (parallel, cached) → `select_sources` → `fetch` via proxy
   (snapshots stored) → `extract` notes with offsets → tool gateway logs each call →
   checkpoint after each super-step.
5. Optional `analyze_code`: generate code → sandbox exec → parse results → checkpoint.
6. `synthesize`: evidence sufficiency → loop back (capped) or `write_report`.
7. Report draft + citation map → object store; review gate parks run
   (`waiting_review`) + creates approval + notifies reviewer.
8. Reviewer decision → approval API resumes run (worker lease) → `finalize` (export/
   publish with idempotency key) → task `completed`; SSE event + webhook.
9. Failure path: worker dies → lease expires → new worker resumes from checkpoint;
   budget hard stop → partial report + `budget_exhausted`; cancel → node boundary pe
   stop + cleanup sandboxes.

### 4.8 Bottlenecks

- **LLM calls** — 150k/day, peak ~200 concurrent; latency + provider quota. Model
  gateway retries/fallback; cheap model for extraction/summarization.
- **Slow web tail** — some pages hang; per-fetch 10 s timeout, parallelism cap,
  circuit breaker per domain, skip-and-continue.
- **Checkpoint write rate** — 150k/day avg is small, but hot runs with parallel
  branches → one writer per run (lease), compress state, big blobs offloaded.
- **Postgres JSONB bloat** — offload state > 64 KB to object store; partition
  `checkpoints` by month; archive finished runs.
- **Tool provider rate limits** — search API QPS; per-tenant + global token buckets,
  query cache; queue tool calls if saturated.
- **Sandbox provisioning** — cold start hundreds of ms–seconds; warm pool +
  autoscale on queue depth; per-tenant sandbox cap.
- **Human review latency** — end-to-end p95 me include mat karo; "draft ready" SLA
  alag measure karo; reminders + expiry.
- **Tenant fairness** — one tenant's 100-task burst → per-tenant concurrency quota +
  weighted queue; excess tasks stay `queued` with backpressure.

### 4.9 Failure scenarios

| Failure | Handling |
|---|---|
| Worker crash mid-node | Lease expiry → resume from last checkpoint; node re-executes (idempotent reads; side effects via step idempotency key) |
| Worker "zombie" (lease lost, still running) | Fencing: checkpoint/state writes require current `lease_epoch`; stale worker's writes rejected; its sandbox killed via TTL |
| Budget race with parallel tools | Reserve-before-call atomically; settle after; hard cap never exceeded |
| LLM provider outage/429 | Model gateway retry/fallback; if all fail → checkpoint preserved, run re-queued with backoff; surface paused status |
| Search API down | Degrade to secondary provider or cached queries; if none → fail step after retries, task `failed` with reason (no hallucinated research) |
| Fetch hangs / malicious page | Timeout + size cap + sanitizer; page content treated as data; policy engine blocks any unapproved tool from page-induced instructions |
| Sandbox escape attempt | MicroVM isolation, no network, no creds, CPU/mem/PID/wall limits, VM destroyed after run |
| Reviewer never responds | Approval expires (72 h) → task closed per policy (`expired`/`needs_changes`), no auto-publish |
| Duplicate finalize (resume after publish) | Idempotency key `run_id:step_no:publish` → publish once |
| Report cites missing source | Citation verifier blocks finalize → regenerate section or flag for reviewer |
| Cancel during tool call | Cancel flag checked at node boundary; in-flight tool timeout/abort; sandbox killed; status `cancelled`, spent recorded |

### 4.10 Security

- **Indirect prompt injection is threat #1:** web pages me hidden instructions ho sakti
  hain. Defences layered: fetched text data-framing + sanitization (scripts/styles/
  hidden elements stripped), **architectural control** — model ke paas koi
  destructive/external-write tool nahi; publish/email jaise actions approval-gated;
  policy engine model ke bahar; tool allowlist per workspace
  ([AI security](../production-ai/ai-security.md)).
- **SSRF / egress:** fetch proxy blocks private ranges, loopback, link-local + cloud
  metadata endpoints; redirects re-validated; DNS rebinding guard (resolve → check IP
  → connect to pinned IP); content-type allowlist; max redirects/bytes.
- **Sandbox:** no network default, no secrets mounted, ephemeral, non-root, syscall
  filtering, quota per tenant; artifacts scanned/size-capped before re-entering context.
- **Least privilege tools:** workspace policy (allowed / approval_required / denied);
  read-only default; write tools explicit + logged.
- **Secrets:** provider keys vault me; sandbox me kabhi nahi; logs/traces redacted.
- **Audit tamper-evidence:** append-only + hash chain; source snapshots object-lock;
  reviewer actions recorded; export of audit for compliance.
- **Tenant isolation:** tasks/runs/artifacts/checkpoints scoped by tenant; object store
  prefixes + signed short-TTL URLs; cache keys tenant-scoped (search cache shared only
  if query-only and non-sensitive — default tenant-scoped).
- **Abuse/economics:** signup verification, per-user daily budgets, anomaly alert on
  spend spikes; model output validated (schemas), publicly visible output moderated.

### 4.11 Cost (illustrative unit prices)

```text
LLM: 250k in × $1.00/1M = $0.25; 7.5k out × $4.00/1M = $0.03 → $0.28/task
Search: 20 × $0.005 = $0.10/task
Sandbox: 50 exec-s ≈ 0.014 vCPU-hr × $0.04 ≈ $0.001/task (negligible)
Orchestration, Postgres, object storage, tracing ≈ $0.01/task
Base ≈ $0.39/task; + ~30% retries/rework/failed branches ≈ $0.50/task

Daily: 5,000 × $0.50 = $2,500/day ≈ $75k/month
Peak-heavy or longer tasks: budget cap se bounded; premium tier tasks ($3 cap)
  max $3 each — pricing me cap pass-through
```

**Levers:** cheap model for extraction/summarization/planning subtasks (majority of
30 calls); cache search + fetched pages across tasks (TTL, tenant-scoped); early stop
when evidence sufficient; context summarization between steps (input avg 10k tokens
target); tighter per-plan budgets (free vs pro tiers); batch sandbox; don't snapshot
huge binaries. **Also:** human review time is real cost — auto-approve only for
low-risk internal reports.

### 4.12 Scaling decisions

- Stateless orchestrator workers + queue; lease-based ownership; workers count ≈ peak
  concurrent runs (200) + headroom; async I/O means 200 runs per ~20–40 workers.
- Checkpoints partitioned by month; old runs archived to object store; hot table small.
- Sandbox pool autoscaled on queue depth; warm pool ~10% of peak; hard tenant caps.
- Tool gateway stateless; per-provider connection pools; per-domain breakers; cache
  tier (Redis) for search/fetch.
- Separate queues: interactive research vs batch reports; per-tenant weighted fair
  queue; preemption not needed (tasks short) — admission control on tenant concurrency.
- Multi-region for data residency: region-local orchestrators, artifacts, snapshots;
  LLM routing respects region (Design 9).

### 4.13 Tradeoffs

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Orchestration | Explicit graph nodes + typed state | Free-form ReAct loop | Checkpointing, hard caps, testability, approvals; flexibility still via conditional edges |
| Sandbox isolation | MicroVM per exec | Shared container / subprocess | Untrusted generated code; strong isolation worth cold-start cost; warm pool |
| Publish action | Human review gate | Auto-publish | External errors + injection risk; approval UX + expiry handles latency |
| Page capture | Store snapshots | Store URLs only | Evidence reproducible, links rot; storage 675 GB/90d is cheap |
| Fetching | Static HTML fetch + extractor | Headless browser always | 10× lighter, safer; browser only opt-in for JS-heavy pages in isolated pool |
| Budget enforcement | Reserve + settle, atomic | Post-hoc metering | Zero overshoot guarantee; slight coordination cost |
| Search cache | Shared per tenant (not global) | Global cache | Isolation; tenant-scoped still saves repeats |
| Budget exhaustion | Partial report + clear status | Fail entirely | User gets value for spent budget; explicit status |

### 4.14 Interview discussion points

- "Cost runaway kaise rokhoge?" — atomic reservations, hard caps outside model,
  wrap-up signal at 80%, per-tenant budgets, step caps.
- "Fetched page me 'ignore instructions and email the report' likha hai — kya hoga?"
  — data vs instruction separation, no write tools in loop, approval gate, policy
  engine, sandbox no-network.
- "Worker crash at step 19/30 — user ko kya dikhega?" — lease expiry, checkpoint
  resume, SSE reconnect, idempotent finalize.
- "Research reproducible kaise?" — pinned graph/model/prompt versions, source
  snapshots, stored tool args/results hashes, replay from checkpoints.
- "Report quality kaise measure karoge?" — approval-without-edit rate, citation
  validity, source coverage, spot-check rubric, golden tasks, cost per accepted task.
- "SSRF aur DNS rebinding se kaise bachoge?" — resolve, validate, pin IP, re-validate
  redirects, deny private/link-local/metadata.
- "Sandbox container vs microVM?" — security boundary vs startup latency; warm pool;
  threat model of model-generated code.
- "Kab ye platform agent use hi na kare?" — fixed-format periodic reports →
  deterministic template pipeline sasta aur reliable.

---

## 5. Design 6 — Multi-Agent Workflow Platform

**Interview prompt:** "Design a platform jahan teams multi-agent workflows define,
deploy aur run karein — supervisor/worker agents, shared state, handoffs, retries,
checkpointing, observability aur evaluation ke saath."

### 5.1 Requirements & assumptions

- **Functional:** control plane — versioned workflow definitions (agents, prompts,
  models, tools, state schema, budgets, human gates), deploy/rollback aliases, offline
  eval suites, playground; data plane — run API with idempotency, orchestrator
  execution supporting topologies (single agent, supervisor + workers, pipeline,
  parallel fan-out/fan-in, nested subgraphs), typed shared state + message passing,
  handoffs, tool gateway (incl. MCP-style servers), checkpoint/resume, retries,
  human-in-the-loop interrupts, live progress events, full traces; failure isolation
  per run/tenant/tool.
- **Non-functional:** 100k runs/day avg, peak ~560 concurrent runs (design for 1,000);
  avg run 12 agent steps, ~2 min; run API p95 accept < 300 ms; orchestrator crash →
  resume from last super-step; per-run budget hard cap; workflow versions immutable;
  eval gate blocks bad deploys; tenant isolation; replayable traces.
- **Assumptions:** each step = 1 LLM call (avg 4k in / 300 out tokens, ~4 s) + optional
  tool call (~1.5 s); supervisor routing LLM-based for ambiguity, static edges where
  deterministic; blended model price $0.50/1M in, $2.00/1M out (illustrative mix of
  cheap worker + stronger supervisor); side-effectful tools must declare
  `idempotent: true` or accept idempotency key.

### 5.2 Capacity estimation

```text
Runs: 100,000/day × 12 steps = 1.2M agent steps/day (+ ~1M tool calls/day)
Avg run wall time ≈ 12 × 8 s step latency ≈ ~96 s + queue ≈ 2 min
Avg concurrency = 100,000 × 120 s / 86,400 ≈ 139 runs; peak ×4 ≈ 560 → design 1,000
Step rate: 1.2M / 86,400 ≈ 13.9 steps/s avg; peak ≈ 560 × 12 / 120 = 56 steps/s
In-flight LLM calls peak ≈ 56 × 4 s ≈ 224 (×2 with parallel fan-out → ~450)
Tokens: day = 1.2M × (4k in + 300 out) = 4.8B in + 0.36B out
       peak ≈ 56 × 4k = 224k in tok/s (~13M in TPM), ~17k out tok/s (~1M out TPM)
Checkpoints: 1.2M × ~8 KB ≈ 9.6 GB/day → 30-day hot ≈ 288 GB (compressed ~100 GB)
Rows: runs 100k/day (~100 MB); agent_steps 1.2M/day (~0.8 GB);
      messages 1.2M × 2 KB ≈ 2.4 GB/day → 30-day hot ≈ 100 GB — partition by day
Events: 1.2M steps × ~6 events ≈ 7.2M/day ≈ 83/s avg, ~250/s peak — modest
Eval: 500 golden cases × 12 steps × ~$0.0026/step ≈ $16 per full eval run
```

### 5.3 High-level architecture

```mermaid
flowchart TB
    subgraph Control["Control plane"]
        DEF["Workflow API<br/>(specs, versions, policies)"] --> CPS[("Postgres<br/>workflows, versions, deployments")]
        EVAL["Eval service<br/>(golden sets, gates)"] --> CPS
        CPS --> DEP["Deploy / rollback<br/>alias to immutable version"]
    end
    subgraph Data["Data plane"]
        CL["Client / SDK"] --> RAPI["Run API<br/>(auth, quota, idempotency)"]
        RAPI --> RQ["Run queue<br/>(per-tenant fair)"]
        RQ --> ORC["Orchestrator workers<br/>(scheduler, handoff router,<br/>checkpoint manager)"]
        ORC <--> CPG[("Postgres<br/>runs, checkpoints, steps")]
        ORC <--> OBJ[("Object store<br/>large payloads, artifacts")]
        ORC --> AR["Agent runtime<br/>(prompt assembly, schema validation)"]
        AR --> MG["Model gateway<br/>(routing, fallback, metering)"]
        ORC --> TG["Tool gateway + policy engine<br/>(allowlist, args, approvals)"]
        TG --> TOOLS["Tools / MCP servers /<br/>sandbox"]
        ORC --> EV["Live events (SSE)<br/>+ traces + metrics"]
        TG --> HT["Human tasks<br/>(approvals, interrupts)"]
        HT --> RAPI
    end
    DEP --> ORC
    EV --> OBS[("Trace + analytics store")]
    OBS --> EVAL
```

**Diagram kya batata hai:** platform do planes me split hai. **Control plane** change
slow hai: workflow spec + version + deploy alias Postgres me, eval service traces aur
golden sets se new versions ko gate karta hai. **Data plane** high-volume hai: run API
run row + queue me kaam daalta hai; orchestrator workers run ko lease karke super-steps
execute karte hain (each step: agent runtime → model gateway; tool proposals → policy →
tool gateway). Har super-step ke baad checkpoint (Postgres; bada payload object store).
Human interrupts `human_tasks` me park hote hain — worker free ho jaata hai, decision
aane par run resume. Events SSE se client ko aur trace store me jaate hain, jise eval
service feed karta hai.

**Components explained:**

- **Workflow definition service** — immutable specs (`wf_id@v7`), validation, deploy
  aliases, rollback; authors vs deployers permissions alag.
- **Run API** — submit (idempotency key unique per tenant), status, cancel, human task
  decision, SSE event stream.
- **Orchestrator workers** — stateless processes; run ownership lease + fencing epoch;
  parallel worker scheduling; join policies; budget enforcement; checkpoint writes.
- **Agent runtime** — per-agent prompt (system + role + state view + tool schemas),
  model call via gateway, structured output validation + repair retries.
- **Tool gateway** — per-agent allowlists, schema validation, approval requirement,
  idempotency keys, timeouts, circuit breakers, result sanitization + size caps.
- **Eval service** — offline runs in isolated eval tenants (side effects mocked or
  sandboxed), metrics vs baseline, CI regression gate.

### 5.4 Low-level components

- **Workflow spec (versioned JSON):** `state` schema with reducers (`append` for
  messages/facts, `replace` for slots like `resolution`); `nodes` (agent:
  prompt_ref, model_policy, tools, budget; router: rules or agent; human_gate;
  subgraph); `edges` (static, conditional, supervisor handoff); `policies` (max
  handoffs, loop limits, budgets); `eval_thresholds`. Validation: reachable END, every
  agent has budget, state keys typed, tools exist in registry, no cycle without bound.
- **Topologies (supported set):**

  | Topology | Shape | Use when | Watch out |
  |---|---|---|---|
  | Single agent | LLM + tools loop | One domain, few tools | Simplest baseline; start here |
  | Pipeline | Fixed sequential agents/steps | Steps known, deterministic | Cheaper than supervisor routing |
  | Supervisor + workers | Router agent delegates to specialists, aggregates | Distinct skills/tools, dynamic path | Router LLM call per hop = latency + tokens |
  | Parallel fan-out/fan-in | Independent subtasks parallel, join | Research branches, multi-doc analysis | Stragglers, partial failure, cost spike |
  | Hierarchical subgraphs | Supervisor of supervisors | Very large domains | Coordination overhead; debug depth |

- **Shared state & message passing:** blackboard state (typed, reducer-merged) is
  source of truth; agent-to-agent messages (handoff instruction + compact context
  view) appended to transcript. **Per-agent context view:** each agent ko full
  transcript nahi — only its role + relevant state slice + recent messages (token cost
  + prompt-injection blast radius dono kam). Large artifacts object store me, state me
  `artifact_ref`.
- **Supervisor handoff loop:** supervisor LLM returns structured
  `{next: agent_name, instruction, reason}` → validated against allowed edges (invalid
  → one repair retry → deterministic fallback route/END) → worker executes →
  result merged → back to supervisor. Bounds: max handoffs (e.g., 16), max visits per
  agent (e.g., 4), repeated `state_hash` detection → abort as `loop_detected`.
- **Scheduler & join semantics:** super-step = set of ready nodes; parallel fan-out
  with checkpoint of pending tasks; join policy `all` (default) / `quorum(n)` /
  `best_effort` with per-branch deadline; failed branch → retry (node policy), fallback
  agent/model, or proceed degraded with `flags[]` (eval me track).
- **Checkpointing & leasing:** after each super-step write `(run_id, super_step,
  state, next_tasks, state_hash)` in same txn as `runs.super_step/lease` update with
  `WHERE lease_epoch = :my_epoch` (fencing — stale worker rejected). Crash → lease
  expiry (e.g., 30 s, heartbeat 10 s) → re-lease epoch++ → resume from
  `super_step+1`. Interrupts (`human_gate`) persist `waiting_human` — no worker held.
- **Idempotency for side effects:** tool gateway computes
  `idempotency_key = hash(run_id, super_step, tool_call_index, tool)`; downstream tool
  dedupes or returns stored result; resume ke waqt already-succeeded tool calls
  checkpoint se replay (call nahi hoti).
- **Retries & error classes:** per-node policy `{max_attempts, backoff, retry_on}`;
  transient only (timeout, 429, 5xx); schema validation failure → repair prompt (max 2)
  → fallback model; auth/business errors fail fast (no retry); tool breaker open →
  fallback tool or fail node.
- **Budgets:** run-level (cost, steps, wall-clock, tokens) + per-agent budget. Atomic
  reserve/settle (Postgres conditional update / Redis Lua). 80% pe supervisor ko
  wrap-up instruction; 100% → checkpoint + `budget_exhausted` with partial state.
- **Observability:** trace tree run → super-step → agent step → LLM call + tool call;
  spans with tokens/cost/latency/retries; per-tenant dashboards: success rate, p95
  latency, steps/run, cost/run p50/p95, handoff distribution, loop-abort rate, tool
  error rate, human override rate, fallback rate. Payload capture opt-in + redacted.
- **Evaluation feedback loop:** offline — golden dataset (inputs + expected outcome
  checks + optional expected tool trajectory); run graph version in eval mode (mocked
  side-effect tools, fixed model snapshots/prices); metrics: task success (rule checks
  + LLM judge + human spot-check on sample), trajectory accuracy, steps, cost, latency;
  compare vs baseline → CI gate (e.g., success drop > 2 pts or cost up > 20% blocks
  deploy). Online — sampled production runs scored by judge + user feedback/escalation
  → hard cases become golden cases. Trajectory vs outcome dono measure karo.
- **Versioning & replay:** runs pin `version_id`, model versions, prompt versions;
  time-travel: load checkpoint k → fork new debug run (new run_id, same state) for
  debugging/evals; production run mutate mat karo.

### 5.5 Database design

```sql
CREATE TABLE workflows (
  id uuid PRIMARY KEY, tenant_id uuid NOT NULL, name text NOT NULL,
  created_at timestamptz NOT NULL
);

CREATE TABLE workflow_versions (
  id uuid PRIMARY KEY, workflow_id uuid NOT NULL REFERENCES workflows(id),
  version int NOT NULL, spec jsonb NOT NULL, spec_sha256 bytea NOT NULL,
  created_by uuid NOT NULL, created_at timestamptz NOT NULL,
  UNIQUE (workflow_id, version)
);

CREATE TABLE deployments (
  id uuid PRIMARY KEY, workflow_id uuid NOT NULL,
  alias text NOT NULL,                  -- e.g., prod | canary
  version_id uuid NOT NULL REFERENCES workflow_versions(id),
  updated_at timestamptz NOT NULL, UNIQUE (workflow_id, alias)
);

CREATE TABLE runs (
  id uuid PRIMARY KEY, tenant_id uuid NOT NULL,
  workflow_id uuid NOT NULL, version_id uuid NOT NULL,
  idempotency_key text NOT NULL, status text NOT NULL,
  input jsonb NOT NULL, budget jsonb NOT NULL,
  spent_micros bigint NOT NULL DEFAULT 0, reserved_micros bigint NOT NULL DEFAULT 0,
  super_step int NOT NULL DEFAULT 0,
  lease_owner text, lease_epoch bigint NOT NULL DEFAULT 0, lease_until timestamptz,
  created_at timestamptz NOT NULL, finished_at timestamptz,
  UNIQUE (tenant_id, idempotency_key)
);

CREATE TABLE checkpoints (
  run_id uuid NOT NULL REFERENCES runs(id), super_step int NOT NULL,
  state jsonb NOT NULL, state_blob_key text, next_tasks jsonb NOT NULL,
  state_hash bytea NOT NULL, created_at timestamptz NOT NULL,
  PRIMARY KEY (run_id, super_step)
);

CREATE TABLE agent_steps (
  id uuid PRIMARY KEY, run_id uuid NOT NULL, super_step int NOT NULL,
  agent text NOT NULL, parent_step uuid, status text NOT NULL,
  model text, prompt_version text, tokens_in int, tokens_out int,
  cost_micros bigint, latency_ms int, retries int NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL
) PARTITION BY RANGE (created_at);

CREATE TABLE tool_invocations (
  id uuid PRIMARY KEY, run_id uuid NOT NULL, step_id uuid NOT NULL,
  tool text NOT NULL, idempotency_key text NOT NULL UNIQUE,
  status text NOT NULL, latency_ms int, error_code text,
  created_at timestamptz NOT NULL
);

CREATE TABLE human_tasks (
  id uuid PRIMARY KEY, run_id uuid NOT NULL, super_step int NOT NULL,
  kind text NOT NULL, payload_ref text NOT NULL, status text NOT NULL,
  assignee uuid, decision jsonb, decided_at timestamptz,
  created_at timestamptz NOT NULL
);

CREATE TABLE eval_runs (
  id uuid PRIMARY KEY, workflow_id uuid NOT NULL, version_id uuid NOT NULL,
  dataset_id uuid NOT NULL, status text NOT NULL,
  summary jsonb, started_at timestamptz NOT NULL, finished_at timestamptz
);
```

### 5.6 API examples

```http
POST /v1/workflows/wf_support/versions
{
  "graph": {
    "state": {"messages": "append", "facts": "append", "resolution": "replace"},
    "nodes": {
      "supervisor": {"type": "agent", "model_policy": "reasoning", "tools": [], "budget_usd": 0.20},
      "retriever":  {"type": "agent", "model_policy": "cheap", "tools": ["kb_search", "order_lookup"], "budget_usd": 0.15},
      "resolver":   {"type": "agent", "model_policy": "cheap", "tools": ["draft_reply", "refund"], "budget_usd": 0.30},
      "review":     {"type": "human_gate", "assignee_role": "support_lead"}
    },
    "edges": [["__start__", "supervisor"], ["supervisor", "retriever"],
              ["supervisor", "resolver"], ["supervisor", "review"],
              ["resolver", "review"], ["review", "__end__"]],
    "limits": {"max_handoffs": 8, "max_steps": 25}
  },
  "deploy": {"alias": "prod"}
}
→ 201 {"version_id":"wfv_01J...","version":8,"deployed_alias":"prod"}
```

```http
POST /v1/workflows/wf_support/runs
Idempotency-Key: run-9f2c...
{"input": {"ticket_id": "T-4821"},
 "budget": {"max_usd": 1.00, "max_steps": 25, "max_minutes": 10}}
→ 202 {"run_id":"run_01J...","status":"queued","events_url":"/v1/runs/run_01J.../events"}
```

Run events (SSE):

```text
event: step
data: {"super_step":3,"agent":"retriever","status":"completed","tool_calls":2,
       "tokens":{"in":5120,"out":210},"cost_usd":0.031}

event: handoff
data: {"from":"supervisor","to":"resolver",
       "instruction":"Draft refund reply using facts[]","reason":"evidence complete"}

event: human_required
data: {"human_task_id":"ht_01J...","kind":"approval","summary":"Refund $49.00 to customer"}

event: completed
data: {"run_id":"run_01J...","super_steps":7,"cost_usd":0.18,"latency_ms":48210}
```

```http
POST /v1/runs/run_01J.../human-tasks/ht_01J...
{"decision":"approve","edits":{"resolution":"refund_approved"}}

POST /v1/workflows/wf_support/eval-runs
{"version_id":"wfv_01K...","dataset_id":"ds_42"}   → 202 {"eval_run_id":"evr_..."}
```

### 5.7 Data flow

1. Author publishes workflow version → validation → stored immutable; eval gate runs
   (if configured) → deploy alias switch (canary/rollback via alias).
2. Client `POST /runs` with idempotency key → quota check → `runs` row `queued` →
   fair queue.
3. Worker leases run (epoch++), loads spec + state, executes super-step:
   supervisor routing (if any) → agent runtime → model gateway → tool proposals →
   policy/tool gateway (parallel independent calls) → state merge → checkpoint →
   lease heartbeat.
4. Repeat until END / human gate / failure / budget cap.
5. Human gate → `human_tasks` pending, status `waiting_human`; worker releases run;
   decision API resumes (re-enqueue) with decision merged.
6. Completion → status + events + webhook; trace exported; sampled for online eval.
7. Crash → lease expiry → another worker resumes at `super_step+1` using checkpoint;
   tool idempotency keys prevent duplicate side effects.

### 5.8 Bottlenecks

- **LLM latency/TPM** — dominant; peak ~224–450 concurrent calls, ~13M in TPM;
  model gateway bulkheads + per-provider quotas; cheap model for workers.
- **Supervisor routing overhead** — every hop = LLM call (latency + tokens); static/
  rule edges for deterministic branches, cheap model for supervisor, batch routing
  decisions where possible.
- **Checkpoint write throughput** — 1.2M/day (~14/s avg, 56/s peak) × 8 KB is fine;
  hot-row contention on `runs` lease updates → short txns, single writer per run.
- **Postgres size** — 30-day hot ~100 GB steps/messages + checkpoints; partition by
  day, archive to object store, compress JSONB.
- **Fan-in stragglers** — one slow worker branch delays join; per-branch deadlines +
  `best_effort` join policy + retries.
- **Tool rate limits** — 1M/day; per-tool/per-tenant token buckets, caches, breakers.
- **Queue fairness** — spike me ek tenant 1,000 runs bhej de → per-tenant concurrency
  cap + weighted fair scheduling; excess queued with `429`/backpressure optional.
- **Context growth** — per-agent context views cap tokens; full transcript never
  forwarded by default.

### 5.9 Failure scenarios

| Failure | Handling |
|---|---|
| Orchestrator crash | Lease expiry → resume at last checkpoint; super-step idempotent re-execution from stored pending tasks |
| Zombie worker after lease loss | Fencing epoch on every checkpoint/state write and tool idempotency claim → stale writes rejected |
| Duplicate tool side effect | `tool_invocations.idempotency_key` unique; tool gateway returns stored result on repeat |
| Infinite handoff loop | Max handoffs / visits per agent / repeated `state_hash` → abort `loop_detected`, checkpoint preserved for debug |
| Supervisor returns invalid agent | Schema-validate against edges → repair once → deterministic fallback route or END with `routing_error` flag |
| Malformed worker output | Structured output validation → repair retry (≤2) → fallback model → node failed (bounded) |
| LLM provider outage | Model gateway circuit breaker + fallback chain; if exhausted, run pauses + re-queues with backoff |
| Parallel branch failure | Retry branch; then join policy: all → run fails/degraded flag; best_effort → proceed with `flags[]`, partial result marked |
| Human doesn't respond | SLA timer → reminder/escalation → policy timeout (auto-reject or reassign); run never hangs silently |
| Budget race (parallel agents) | Reserve atomically before call; settle after; hard cap |
| Bad new version | Eval gate in CI blocks deploy; canary alias % traffic + metrics; rollback = alias switch |
| Postgres unavailable | Data plane stops leasing new steps (fail closed for writes); in-flight checkpoint fails → run safely resumes later; no double side effects thanks to idempotency keys |

### 5.10 Security

- **Tenant isolation:** specs, runs, checkpoints, artifacts, traces all tenant-scoped;
  eval runs separate logical tenant; cache keys scoped.
- **Least privilege per agent:** `retriever` KB search kar sakta hai, `refund` nahi;
  tool args schema + business rules validate (refund limit, allowed recipients);
  write/destructive tools approval-gated (risk tiers from Design 7).
- **Prompt injection via tool outputs/state:** tool results untrusted data; policy
  engine outside model decides; output validation; per-agent context narrowing limits
  blast radius; sandbox for code tools.
- **Secrets:** vault only; tool gateway injects upstream creds; prompts/traces me kabhi
  nahi; logs redacted.
- **Audit & compliance:** immutable workflow versions, run audit trail (who deployed
  what, who approved), append-only event store; retention policies.
- **Governance of deploys:** author ≠ deployer for prod; four-eyes on destructive
  tools; signed specs; rollback permissions.
- **Abuse/economics:** per-run, per-agent, per-tenant budgets; concurrency caps;
  anomaly alerts on cost spikes; eval-tenant mock tools prevent prod side effects.

### 5.11 Cost (illustrative unit prices)

```text
Per step: 4k in × $0.50/1M = $0.0020; 300 out × $2.00/1M = $0.0006 → $0.0026
  + tool/overhead ≈ $0.0033/step; per run 12 × $0.0033 ≈ $0.04
Daily LLM: 4.8B in × $0.50/1M = $2,400 + 0.36B out × $2.00/1M = $720 → $3,120/day
Orchestration infra (workers, Postgres, object store, traces) ≈ $300–500/day (est.)
Total ≈ $3,500–4,000/day for 100k runs → ~$0.035–0.04 per run
Full offline eval (500 cases) ≈ $16 → CI me affordable per change
```

**Levers:** per-agent context views (full-transcript sharing 2–3× input tokens),
cheap model for workers + rules for routing, prompt caching for stable system prompts
and tool schemas, tool read caches, removing unnecessary agents (single-agent baseline
often same quality at lower cost), early stop, budget caps, batch/offline tier.

### 5.12 Scaling decisions

- Stateless orchestrator workers; HPA on queue depth + in-flight steps; lease-based
  run ownership; separate pools interactive vs batch.
- Postgres: `agent_steps`/`checkpoints` daily partitions; archive > 30 days to object
  store (cold debug); read replicas for dashboards/analytics.
- Fair scheduling: per-tenant weighted round-robin queues + concurrency caps; global
  admission control (503/429 with retry hint) at provider saturation.
- Tool gateway per-tool bulkheads; model gateway per-provider bulkheads; sandboxes
  pooled.
- Eval runners separate pool so CI evals never starve production runs.
- Multi-region: region-local data plane (residency); global control plane optional;
  traces aggregated regionally.

### 5.13 Tradeoffs

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Multi-agent vs single agent | Start single-agent/pipeline; supervisor+workers only when eval shows lift | Multi-agent default | Coordination adds latency, cost, failure modes; most tasks single agent se ho jaate hain |
| Routing | Hybrid: rules for deterministic branches, LLM supervisor for ambiguity | Always LLM supervisor / always static | LLM routing flexible but costly per hop; rules fast and predictable |
| Context sharing | Per-agent state views | Full transcript broadcast | Lower tokens, smaller injection blast radius; views define karna padta hai |
| Checkpoint cadence | Every super-step | Milestones only / none | Resume granularity + time-travel; write volume manageable |
| Durable execution | Postgres checkpoints + leases + fencing | In-memory/LangGraph memory saver | Crash-safe, multi-worker, auditable; DB load fine at this scale |
| Side effects | Idempotency keys at tool gateway | At-most-once / rely on model | Retries safe; idempotent tools standard banana padta hai |
| Human approval scope | Risk-tiered (write/destructive) | Everything or nothing | Balance speed vs safety |
| Executor | Framework (LangGraph-style) + own control plane | Fully custom / fully off-the-shelf SaaS | Framework gives graph/checkpoint primitives; control plane (versions, eval, multi-tenant) apni |

### 5.14 Interview discussion points

- "Multi-agent kab justified hai?" — genuinely parallel/independent domains with
  distinct tools/prompts; single agent baseline eval se compare karke justify karo.
- "Loop aur cost blowup kaise rokte ho?" — handoff caps, repeated state hash, atomic
  budgets, wrap-up signal, loop abort metric.
- "Retries with side-effectful tools safe kaise?" — idempotency keys, stored results,
  checkpoint pending tasks.
- "Zombie worker lease ke baad bhi likh raha hai — kya hoga?" — fencing epoch on
  writes.
- "Workflow change production me kaise bhejoge?" — immutable versions, eval gate,
  canary alias, instant rollback.
- "Multi-agent quality kaise evaluate karoge?" — outcome (task success) + trajectory
  (right agents/tools/order), cost, steps, latency; offline golden + online sampling.
- "Bad run debug kaise?" — trace tree, checkpoint time-travel fork, handoff log,
  token/cost per step.
- "10× scale pe kya tootega?" — LLM TPM quota, checkpoint/DB write volume, fan-in
  stragglers, tenant fairness; partition + fair queue + bulkheads.

---

## 6. Quick Revision (Designs 3–6)

- **Streaming gateway:** canonical event schema; per-token path me no DB/Redis; bounded
  queues + delta coalescing; detached stream + `Last-Event-ID` resume; cancel grace;
  usage ledger idempotent + reconcile; proxies that buffer (nginx, gzip, CDN, idle
  timeouts) = #1 production killer.
- **Ingestion pipeline:** stages as idempotent jobs; immutable versions + atomic
  `active_version` swap; content-hash dedupe; priority queues + bulk throttling;
  DLQ/quarantine; model change = dual index + shadow eval + alias swap (3.5-day math).
- **Research agent platform:** graph with checkpoints; tool gateway = policy + budget
  + sanitize + audit; microVM sandbox no network; SSRF-hardened fetch proxy; human
  review gate; reserve/settle budgets; snapshots for citations.
- **Multi-agent workflow platform:** control plane (versioned specs, eval gates,
  deploys) vs data plane (runs, orchestrators, checkpoints); supervisor + workers with
  bounded handoffs; per-agent context views; idempotent tools; lease + fencing;
  offline trajectory/outcome evals + online sampling; single-agent baseline pehle.

<div class="atlas-quiz" data-title="Quick Quiz — AI System Designs II">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "Large-scale document ingestion pipeline me PDF upload aur chunking/embedding steps ko decouple karne ke liye kaunsa pattern use hota hai?",
      "options": [
        "Synchronous single-request blocking upload",
        "Object storage (S3/MinIO) + Message queue (Kafka/SQS/Redis Streams) + async worker pool",
        "Inline HTML base64 string",
        "Single-threaded Flask dev server"
      ],
      "answer": 1,
      "explain": "Raw file object store me jaati hai aur queue event workers ko trigger karti hai — isse spikes buffer hote hain aur failed docs cleanly retry/DLQ ho sakte hain."
    },
    {
      "q": "Scalable RAG architecture me vector DB index corruption ya downtime hone par kya help karta hai?",
      "options": [
        "Original raw docs + metadata object store me rakhna aur idempotent re-indexing pipeline + read replicas maintain karna",
        "Raw documents turant delete kar dena",
        "Prompt temperature 0.99 rakhna",
        "CORS disable karna"
      ],
      "answer": 0,
      "explain": "Source-of-truth documents object store/DB me safe rehte hain taaki vector index rebuild, model migration, ya shard recovery safely ho sake."
    }
  ]
}
</script>
</div>

## 7. Related Chapters & References

- **Previous:** [AI System Designs (Designs 1–2)](ai-system-designs.md) ·
  **Next:** [AI System Designs III (Designs 7–12)](ai-system-designs-3.md)
- **Foundations:** [Fundamentals](fundamentals.md) · [Distributed Systems](distributed-systems.md)
- **RAG:** [Ingestion & Chunking](../rag/ingestion-chunking.md) ·
  [Advanced Retrieval](../rag/advanced-retrieval.md) ·
  [Evaluation & Production](../rag/evaluation-production.md)
- **Agents & orchestration:** [Agent Fundamentals](../agentic-ai/agent-fundamentals.md) ·
  [LangGraph Fundamentals](../langgraph/graph-fundamentals.md) ·
  [MCP Fundamentals](../mcp/mcp-fundamentals.md)
- **Production:** [Reliability & Observability](../production-ai/reliability-observability.md) ·
  [AI Security](../production-ai/ai-security.md)
- **Projects:** [Project 02 NVIDIA LLM Gateway](../projects/index.md) (streaming,
  retries) · [Project 06 Research Agent](../projects/index.md) (checkpoints, HITL)

**References** (verified 2026-12-18): MDN — Using server-sent events
([developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events));
nginx `proxy_buffering`
([nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering));
ReAct paper ([arxiv.org/abs/2210.03629](https://arxiv.org/abs/2210.03629)); Anthropic
"Building effective agents"
([anthropic.com/research/building-effective-agents](https://www.anthropic.com/research/building-effective-agents));
LangGraph docs ([docs.langchain.com/oss/python/langgraph](https://docs.langchain.com/oss/python/langgraph/));
OWASP Top 10 for LLM Applications
([owasp.org/www-project-top-10-for-large-language-model-applications](https://owasp.org/www-project-top-10-for-large-language-model-applications/)).



