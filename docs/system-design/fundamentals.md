---
title: System Design Fundamentals
---

# System Design Fundamentals — Requirements se API Design tak

## 1. Introduction

Design interview me 90% candidates requirements skip karke directly "microservices lagao"
bolte hain. Strong candidates pehle **numbers nikalte hain**. Yeh chapter fundamentals
cover karta hai: requirements, estimates, scaling patterns, caching, load balancing,
queues, API design, database selection.

## 2. Why does this exist?

Architecture decisions numbers ke bina guessing hain. "10k QPS chahiye" aur "50 QPS
chahiye" — completely different systems. Fundamentals ka mastery = designs jo defend
kar sakte ho.

## 3. Learning objectives

- Functional vs non-functional requirements
- Scalability patterns (vertical → horizontal), load balancing
- Availability/reliability concepts + SLIs/SLOs
- Capacity estimation (numbers!)
- Caching layers, message queues, object storage, CDN
- API design + database selection framework

## 4. Prerequisites

[Networking](../computer-science/networking-web.md) + [DBMS](../databases/dbms-fundamentals.md).

## 5. Conceptual explanation

### Requirements — pehla 5 minutes

- **Functional:** kya karna hai (chat, retrieve, ingest...).
- **Non-functional:** scale (users/QPS), latency budget (chat: p95 < 3s typical),
  availability (99.9% = ~8.7h downtime/year), consistency needs, cost budget, security/
  compliance. **AI-specific:** token budget per user, model quality bar, eval requirements.

### Scaling patterns

- **Vertical:** bigger machine — easy, ceiling, single point of failure.
- **Horizontal:** more machines — needs statelessness (session store Redis me) +
  load balancer.
- **Load balancer types:** L4 (TCP fast) vs L7 (HTTP-aware — routing, headers);
  strategies: round-robin, least-connections, consistent-hash (sticky sessions).
- **Stateless services + externalised state** (DB/Redis) = horizontal scaling ka base.

### Availability & reliability

- Nines: 99.9% (8.8h/yr) → 99.99% (52min/yr). Redundancy (N+1), health checks,
  graceful degradation ([reliability chapter](../production-ai/reliability-observability.md)).
- **SLI/SLO/SLA:** measurement indicator / internal target / external contract.
- Failure domains: single AZ down survive karna design goal.

### Capacity estimation — the numbers skill

Back-of-envelope framework (approximate units yaad rakho):
`1K ≈ 10³, 1M ≈ 10⁶, 1B ≈ 10⁹`; memory numbers: 1KB string ≈ 1KB RAM+.

**Example — AI chat app:**

```text
Assumptions: 1M DAU, average 10 conversations/day/user → 10M chats/day
QPS average = 10M / 86400 ≈ 116 QPS
Peak factor 3–5× → ~350–600 QPS peak
Tokens: avg 2k tokens/chat (in+out) → 20B tokens/day
  → ~230k tokens/sec average; LLM cost @ $0.15/1M in + $0.60/1M out (illustrative)
  → daily cost = (10B in × 0.15 + 10B out × 0.60)/1M = $1500 + $6000 = ~$7.5k/day
Storage: conversation rows 4KB avg → 10M × 4KB = 40GB/day → ~14TB/year (partition!)
Vector store: 5M chunks × 1536 dims × 4B = ~30GB + index overhead (2–3×) ≈ 90GB
```

Yeh numbers hi decisions drive karte hain: ~500 QPS peak = load balancer + N API pods;
40GB/day writes = time-partitioned Postgres/Cassandra-type store; $7.5k/day = caching +
model routing justified.

### Caching layers

- **Client/CDN** — static assets.
- **API cache** — identical deterministic requests (T=0 paths).
- **Application cache (Redis)** — hot objects, sessions, rate-limit counters.
- **LLM-specific:** prompt caching (provider), embedding cache, semantic cache (risky —
  eval-first).
- Cache patterns: cache-aside (default), write-through; invalidation = "hard problem" —
  TTL + explicit purge combine.

### Message queues & workers

Sync request me heavy kaam nahi: queue (RabbitMQ/SQS/Kafka) + workers — ingestion,
embedding pipelines, notifications. Semantics: at-least-once (most common) → **idempotent
consumers** required ([distributed chapter](distributed-systems.md)).

### Object storage & CDN

Files (PDFs, images) object store me (S3-type: infinite scale, cheap, lifecycle rules);
presigned URLs direct upload/download (server se traffic bypass).

### API design

REST resources + status codes ([networking](../computer-science/networking-web.md)) +
pagination + idempotency keys + versioning (`/v1/`) + consistent error shape. AI APIs
me additionally: streaming endpoint variants, token usage in responses, cost headers.

### Database selection framework

| Need | Choice |
|---|---|
| Relational, transactions | PostgreSQL |
| Key-value cache/counters | Redis |
| Massive time-series writes | Cassandra/TimescaleDB |
| Full-text search | Elasticsearch/Postgres FTS |
| Vectors + relational | pgvector |
| Documents (flexible schema) | MongoDB (jab genuinely needed) |

**Default = PostgreSQL** jab tak reason na ho otherwise — one DB,SQL, transactions,
FTS + pgvector.

## 6. Visual explanation

```mermaid
flowchart LR
    U["Users"] --> CDN["CDN"] --> LB["Load balancer"]
    LB --> API["Stateless API pods ×N"]
    API --> CACHE[("Redis")]
    API --> DB[("PostgreSQL")]
    API --> Q["Queue"] --> W["Workers"]
    API --> LLM["LLM provider(s)"]
    W --> OBJ[("Object storage")]
```

**Diagram kya batata hai:** canonical web backend — stateless API tier, cache, DB,
async workers, object storage. AI systems = yehi + LLM/vector-store components
([next chapters](ai-system-designs.md)).

## 7. Common mistakes

- **Requirements skip** — design context-less ho jaata hai.
- **Numbers galat magnitude** — 10M/day ko 10M QPS samajhna (10⁴× off).
- **Har cheez microservices** — modular monolith pehle; team size relevant.
- **Cache ko source of truth maanna** — cache miss = correctness path test karo.
- **Availability ko single-deployment me assume** — redundancy explicit design.

## 8. Exercises (condensed)

1. 5M DAU news feed: QPS + storage estimate karo (read-heavy assumptions).
2. Rate limiter design: Redis token bucket — API + data model + edge cases.
3. URL shortener: write/read QPS, ID scheme (base62 + collision strategy).
4. Upar chat-app estimate me model routing (30% cheap model) ka cost impact compute.

**Answers:** 4 — cheap model cost ≈ 20% of premium → total ≈ 0.7×$7.5k ≈ $5.3k/day
(approx; assumptions state karo).

## 9. Interview Questions (condensed)

**Q1. Latency vs throughput tradeoff?** — Latency = single request time; throughput =
total capacity. Batching throughput badhaata hai, per-request latency badha sakta hai —
workload decide karta hai.

**Q2. Caching strategy for AI endpoints?** — Deterministic paths (T=0) cache-aside +
TTL; embedding cache by text-hash; semantic cache eval-gated; user-specific data kabhi
shared cache me nahi bina key-scoping ke.

**Q3. Consistent hashing ka use?** — Cache/DB sharding me node add/remove par minimal
key movement; sticky routing for session affinity.

## 10. Quick Revision

- Requirements → estimates → architecture → deep dive → tradeoffs (interview script).
- Statelessness + LB + cache + queue = scaling toolkit.
- Numbers: DAU → QPS → tokens → cost — har design me.
- DB selection: Postgres default + reason-based exceptions.

## 11. Related Chapters & References

<div class="atlas-quiz" data-title="Quick Knowledge Check — AI System Design">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Multi-tenant AI SaaS me semantic/exact answer cache key me kya hona mandatory hai?",
        "options": ["tenant_id (+ ACL/role scope) aur model/index version", "Sirf user ka raw question string", "Client IP address"],
        "answer": 0,
        "explain": "Tenant scope na ho to Tenant A ka cached private answer Tenant B ko leak ho sakta hai."
      },
      {
        "q": "Heavy PDF ingestion jobs ko API request thread ke andar run karne ke bajaye kahan bhejna chahiye?",
        "options": ["Message queue + async background workers", "Frontend JavaScript", "HTTP GET header"],
        "answer": 0,
        "explain": "Async queue + worker pool API latency low rakhta hai aur retries/DLQ/rate-limiting clean banata hai."
      }
    ]
  }
  </script>
</div>

- [Distributed Systems](distributed-systems.md) → [AI System Designs](ai-system-designs.md)

**References** (verified 2026-12-18): System Design Primer —
[github.com/donnemartin/system-design-primer](https://github.com/donnemartin/system-design-primer)

## Flashcard Interview Q&As (Deep Review)

**Q4. Vertical vs Horizontal scaling stateless AI gateways aur stateful Vector DBs par kaise alag apply hoti hai?**
*Answer:* Stateless FastAPI gateways load balancer ke peeche horizontally auto-scale ho jaate hain jab rate-limit/session state Redis me ho, jabki single-node HNSW vector DBs pehle vertical RAM/GPU scaling aur phir sharding maangte hain. `[tags: system-design, scaling]`

**Q5. Consistent Hashing distributed semantic caches ya vector shards me node add/remove par cache miss storm kaise rokta hai?**
*Answer:* Naive `hash(key) % N` N badalte hi ~90%+ keys remap karke massive cache miss wave bhejta hai; hash ring with virtual nodes sirf `1/N` keys adjacent nodes par shift karta hai. `[tags: system-design, distributed]`

**Q6. CAP theorem ke context me distributed rate limiter / billing ledger me Availability vs Consistency trade-off?**
*Answer:* Billing ledger aur auth revocation strict Consistency (CP) maangte hain taaki double-spend ya revoked key na chale, jabki edge rate-limiting brief partition me slight local over-admission tolerate karke high Availability (AP) chun sakti hai. `[tags: system-design, distributed]`

**Q7. Write-Through vs Write-Behind (Write-Back) caching RAG metadata aur telemetry analytics me kab choose karein?**
*Answer:* Write-Through cache aur DB dono synchronously update karke strong consistency deta hai par write latency badhata hai; Write-Behind fast async telemetry buffering ke liye great hai at risk of un-flushed node crash loss. `[tags: system-design, caching]`

**Q8. Message Queue (Kafka/Redis Streams/SQS) + Dead-Letter Queue (DLQ) RAG ingestion pipelines ko resilient kaise banate hain?**
*Answer:* Heavy PDF OCR aur embedding jobs async decouple hone se HTTP uploads instant `202 Accepted` return karti hain, aur corrupt PDFs retries exhaust karke DLQ me quarantine hokar healthy worker pool block nahi kartin. `[tags: system-design, queues]`

**Q9. Backpressure aur Load Shedding cascading server outages ko overload spikes par kaise prevent karte hain?**
*Answer:* Jab queue depth ya KV cache utilization threshold cross kare toh bina bounded timeout wait kiye naye low-priority requests `429`/`503` par turant shed karne se active requests healthy SLA me finish ho paati hain. `[tags: system-design, reliability]`

**Q10. Circuit Breaker ke 3 states (`CLOSED`, `OPEN`, `HALF_OPEN`) multi-provider LLM gateways me kaise transition hote hain?**
*Answer:* Normal calls `CLOSED` rehte hain; consecutive failures/timeouts threshold hit karne par `OPEN` turant primary skip kar secondary provider use karta hai; cooldown ke baad `HALF_OPEN` ek probe call se recovery verify karta hai. `[tags: system-design, resilience]`

**Q11. Idempotency keys (`Idempotency-Key` header) mobile/unstable client retries par duplicate LLM charges ya workflows kaise rokti hain?**
*Answer:* Client retry par server Redis/DB me saved key check karke duplicate model execution aur duplicate DB side-effect run karne ke bajay cached original result ya in-progress conflict status return karta hai. `[tags: system-design, api]`
