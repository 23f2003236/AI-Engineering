---
title: ML & AI System Design Round Guide (15 Worked Problems)
description: How to structure 45-minute AI system design rounds plus 15 worked problems with clarifying questions, requirements, Mermaid diagrams, trade-offs, rubrics, and Part 17 deep-dive links.
tags: [interview, system-design]
status: evergreen
difficulty: intermediate
---

# ML & AI System Design Round — 15 Worked Questions & Rubrics

45-minute AI System Design interview me interviewer ek vague prompt deta hai (*"Design an Enterprise RAG Copilot"*). Panic karne ki jagah hamesha is **6-step delivery script** par raho:

1. **Clarify Scope (5m):** Users, modality, latency SLA (**TTFT** vs total completion), strictness of citations/ACL, privacy/residency.
2. **Back-of-the-Envelope Math (5m):** QPS, tokens/sec, prompt cost, embedding storage, KV cache VRAM ([Capacity Drills](../system-design/capacity-estimation-drills.md)).
3. **High-Level Diagram (10m):** Client -> Gateway -> Cache -> Retrieval / Orchestrator -> Model -> Guardrails -> Telemetry.
4. **Data & Failure Deep Dive (15m):** Ingestion lag, index staleness, 429 cascades, prompt injection, multi-tenant ACL filtering.
5. **Evaluation & Rollout (5m):** Offline golden set, shadow/canary deploys, hallucination alerts.
6. **Trade-offs Summary (5m):** Latency vs recall, accuracy vs GPU/API cost.

> *Note:* Har question me diye scale numbers typical interview scenarios ke **worked assumptions** hain, kisi real deployment ke unverified claims nahi.

---

## SD1. Enterprise Multi-Tenant RAG Assistant with Strict Document ACLs

**Deep Dive:** [Part 17 — Scalable Enterprise RAG System](../system-design/ai-system-designs.md)

**Clarifying Questions:** Kya permissions user/group level par real-time enforce honge? PDF/tables ka layout complex hai? Citation click karne par exact page snippet chahiye? Stale docs tolerate ho sakte hain ya near-real-time webhook sync chahiye?

**Requirements:**
- **Functional:** Multi-tenant doc ingest, per-user ACL filtering, cited answers, explicit refusal when evidence missing.
- **Non-Functional (Assumptions):** TTFT `< 1.2s`, ACL leak = 0 tolerance (hard pre-filter before/inside search), P99 availability `99.9%`.

```mermaid
flowchart LR
  U[User + JWT] --> GW[API Gateway + Tenant Auth]
  GW --> AC[ACL / Group Resolver]
  GW --> SC[Tenant-Prefixed Cache]
  SC -->|miss| RET[Hybrid Search BM25 + Dense + ACL Pre-Filter]
  RET --> RR[Cross-Encoder / RRF Rerank]
  RR --> GR{Score >= Threshold?}
  GR -->|no| REF[Safe Refusal Response]
  GR -->|yes| LLM[LLM Synthesis + Citations]
```

**Trade-offs:**
- **Pre-filtering ACLs vs Post-filtering:** Post-filtering fast dikhta hai par top-K saare forbidden docs aane par empty results dega; pre-filtering with metadata bitmap safe hai.
- **Single shared index with `tenant_id` vs per-tenant index:** Per-tenant collections isolation simplify karte hain par operational overhead 1000+ tenants par badhta hai; pooled index + mandatory filter + partition key balanced hota hai.
- **Large chunks vs Parent-Child:** Small child chunks improve search precision; returning parent window improves answer coherence.

**Scoring Rubric:**
- *Needs Work:* Sirf "embed docs -> vector DB -> LLM" bolta hai; ACLs aur refusal bhool jaata hai.
- *Solid:* Hybrid search + RRF, tenant metadata pre-filter, threshold refusal, offline golden eval mention karta hai.
- *Strong:* Cross-tenant cache-key isolation, ACL sync lag handling, parent-child chunking, aur failure degradation detail karta hai.

---

## SD2. ChatGPT-Style Token Streaming Inference Gateway

**Deep Dive:** [Part 17 — Streaming LLM API Gateway](../system-design/ai-system-designs-2.md)

**Clarifying Questions:** Kitne concurrent SSE connections? Multi-provider failover (NVIDIA NIM / Bedrock / vLLM) chahiye? Rate limits tokens-per-minute (TPM) ya requests-per-minute (RPM) par enforce karne hain?

**Requirements:**
- **Functional:** SSE token streaming, conversation persistence, cancel/abort mid-stream, structured error events.
- **Non-Functional (Assumptions):** TTFT overhead added by gateway `< 30ms`, graceful client disconnect propagation (stop downstream GPU spend).

```mermaid
flowchart LR
  C[Client SSE] --> LB[L7 Reverse Proxy]
  LB --> GW[FastAPI Async Gateway]
  GW --> RL[Redis Token-Bucket RPM/TPM]
  GW --> CB[Circuit Breaker + Router]
  CB --> P1[Primary LLM Provider]
  CB -->|429/5xx| P2[Fallback Model]
  GW --> DB[(Async Chat Log + Usage DB)]
```

**Trade-offs:**
- **Buffered JSON vs SSE streaming:** Streaming user-perceived latency dramatically kam karta hai, par HTTP proxies buffering (`X-Accel-Buffering: no`) aur partial chunk parser bugs (`choices: []`) handle karne padte hain.
- **Cancel propagation:** Client disconnect par `request.is_disconnected()` watch karke upstream HTTP stream close karna waste GPU tokens bachata hai.
- **RPM vs TPM limiting:** Fixed RPM short prompts ko penalize aur 32k-token prompts ko free pass deta hai; dual RPM + estimated-TPM + post-stream reconciliation accurate hota hai.

**Scoring Rubric:**
- *Needs Work:* Blocking request-response design deta hai ya Nginx/proxy SSE timeouts miss karta hai.
- *Solid:* Non-blocking async workers, Redis rate limits, timeout/backoff + fallback provider cover karta hai.
- *Strong:* Upstream cancellation propagation, partial usage accounting on disconnect, aur slow-consumer backpressure explain karta hai.

---

## SD3. Distributed Document Ingestion & Incremental Re-Indexing Pipeline

**Deep Dive:** [Part 17 — Document Ingestion Pipeline](../system-design/ai-system-designs-2.md)

**Clarifying Questions:** File formats (scanned PDF OCR, Markdown, HTML, DOCX)? Max file size? Update frequency — kya 1 line change par poori 500-page PDF re-embed hogi?

**Requirements:**
- **Functional:** Parse, chunk, deduplicate, embed, upsert vector + lexical indexes atomically.
- **Non-Functional (Assumptions):** Idempotent retries, zero orphaned stale chunks on delete/update, poison-pill quarantine (DLQ).

```mermaid
flowchart LR
  S3[(Object Store / Webhook)] --> Q[Job Queue]
  Q --> P[Parser + OCR Worker]
  P --> H{SHA-256 Changed?}
  H -->|no| SKIP[Skip Embed]
  H -->|yes| CHK[Deterministic Chunker]
  CHK --> EMB[Batch Embedding Pool]
  EMB --> IDX[Atomic Swap: BM25 + Vector DB]
  P -->|corrupt file| DLQ[Dead Letter Queue]
```

**Trade-offs:**
- **Document-level hash vs Chunk-level hash:** Doc hash simple hai; chunk-level hash re-editing large manuals me 90% embedding API cost bacha sakta hai.
- **In-place overwrite vs Blue/Green namespace swap:** Delete-then-insert creates brief empty search windows; upsert new version ID + atomic pointer flip + background GC zero-downtime deta hai.

**Scoring Rubric:**
- *Needs Work:* Synchronous upload-endpoint ke andar embedding aur OCR chalata hai.
- *Solid:* Async workers, DLQ, batch embedding with 429 retry, and deduplication cover karta hai.
- *Strong:* Chunk-level content hashing, partial-update atomicity (BM25 + vector in sync), aur OCR vs native parser routing discuss karta hai.

---

## SD4. Autonomous AI Deep Research Agent Platform

**Deep Dive:** [Part 17 — AI Research Agent Platform](../system-design/ai-system-designs-2.md)

**Clarifying Questions:** Max run duration (10 seconds vs 5 minutes)? Web + internal docs dono search karne hain? Mid-run crash hone par resume kaise hoga? Budget cap per research job?

**Requirements:**
- **Functional:** Query decomposition, parallel sub-searches, evidence synthesis with verified URLs, bounded budget loops.
- **Non-Functional (Assumptions):** Hard wall-clock + token budget termination, step-level state persistence.

```mermaid
flowchart TD
  Q[Research Query] --> P[Planner Node]
  P --> W[Parallel Search Workers]
  W --> E[Evidence Store + Dedup]
  E --> EV{Sufficient & Budget Left?}
  EV -->|refine| P
  EV -->|done / cap hit| SYN[Synthesizer + Citation Verifier]
```

**Trade-offs:**
- **Open loop vs Bounded DAG/State Graph:** Unbounded ReAct agents infinite loops aur huge token bills create karte hain; explicit `iteration_count`, `token_budget`, aur graceful partial-synthesis fallback required hai.
- **Eager full-page fetch vs snippet triage:** Fetching 20 full web pages bloats context; snippet score -> top-5 full fetch -> compress summary saves tokens.

**Scoring Rubric:**
- *Needs Work:* Unbounded `while True` agent loop suggest karta hai bina budget ya citation verification ke.
- *Solid:* Planner/worker/synthesizer split, parallel search, max-iteration stop condition batata hai.
- *Strong:* Durable checkpointing, semantic search dedup, partial-report synthesis on budget exhaustion, aur citation URL verification cover karta hai.

---

## SD5. Multi-Agent Workflow Orchestrator with Human-in-the-Loop (HITL)

**Deep Dive:** [Part 17 — Multi-Agent Workflow Platform](../system-design/ai-system-designs-2.md)

**Clarifying Questions:** Kaunse tool calls irreversible hain (email send, DB write, refund)? Approval wait hours tak chal sakta hai kya? Multi-agent message bloat kaise rokenge?

**Requirements:**
- **Functional:** Graph execution, durable state checkpoints, `interrupt()` pause before side effects, deterministic resume.
- **Non-Functional (Assumptions):** Zero duplicate side-effects on retry (idempotency keys), full audit trail of tool payloads.

```mermaid
stateDiagram-v2
  [*] --> Triage
  Triage --> DraftAction: plan ready
  DraftAction --> WaitApproval: risky tool?
  WaitApproval --> ExecuteTool: human approved
  WaitApproval --> Revise: human edited/rejected
  ExecuteTool --> [*]
```

**Trade-offs:**
- **In-memory vs Postgres/Redis checkpointer:** Process restart ya long-running human approval ke liye persistent checkpointer mandatory hai.
- **Passing full transcript vs typed shared state:** Har agent ko poori history bhejne se instruction drift hota hai; narrow typed schema fields reduce token cost and errors.

**Scoring Rubric:**
- *Needs Work:* Multi-agent chat simulator banata hai jahan agents bina approvals ke DB modify karte hain.
- *Solid:* Persistent checkpoints, interrupt/resume pattern, idempotency keys cover karta hai.
- *Strong:* Narrow state contracts, replay safety against duplicate tool side effects, aur timeout escalation explain karta hai.

---

## SD6. Hardened MCP Tool Execution Platform

**Deep Dive:** [Part 17 — MCP Tool Platform](../system-design/ai-system-designs-3.md)

**Clarifying Questions:** Tools kahan run honge (local developer machine via `stdio` vs shared multi-user cloud via `streamable-http`)? Untrusted inputs prompt injection se aa sakte hain?

**Requirements:**
- **Functional:** Standardized tool/resource discovery, scoped permissions, structured error objects, audit logging.
- **Non-Functional (Assumptions):** Zero path escape, read-only SQL defaults, strict subprocess/network isolation.

```mermaid
flowchart LR
  Host[AI Host / Client] -->|Auth + Scopes| MCP[MCP Server]
  MCP --> VAL[Arg Validator + Path/SQL Sandbox]
  VAL --> FS[(Allowed Workspace Root)]
  VAL --> DB[(Read-Only Replica)]
  MCP --> AUD[(Immutable Tool Audit Log)]
```

**Trade-offs:**
- **Allowlists vs Blocklists:** `SELECT`-only AST/prefix validation + read-only DB role (`PRAGMA query_only` / Postgres RO user) beats fragile regex keyword blacklists.
- **Path containment:** `Path.resolve().relative_to(root)` after null-byte checks prevents both `../` and sibling prefix attacks (`/repo` vs `/repo_secret`).

**Scoring Rubric:**
- *Needs Work:* Raw `eval`/shell/SQL execute karta hai model arguments se.
- *Solid:* Workspace root containment, RO DB user, structured error messages, scoped auth.
- *Strong:* Indirect prompt-injection blast-radius containment, container/nsjail isolation for untrusted code tools, aur audit telemetry discuss karta hai.

---

## SD7. Multi-Provider LLM Inference Gateway & Rate Limiter

**Deep Dive:** [Part 17 — LLM Inference Gateway](../system-design/ai-system-designs-3.md)

**Clarifying Questions:** Single internal SDK interface (`OpenAI-compatible`) chahiye across NVIDIA NIM, Anthropic, aur local vLLM? Per-team spend caps aur shadow traffic chahiye?

**Requirements:**
- **Functional:** Unified schema translation, API key management, per-tenant quota, fallback routing, latency/cost metering.
- **Non-Functional (Assumptions):** Zero single-provider outage impact for critical flows, microsecond local rate decision or Redis Lua atomic check.

```mermaid
flowchart LR
  Apps[Internal Services] --> GW[Inference Gateway]
  GW --> POL[Auth + Budget + PII Guard]
  POL --> BAL[Health & Latency Weighted Balancer]
  BAL --> NIM[NVIDIA NIM]
  BAL --> VLLM[Self-Hosted vLLM]
  GW --> MET[Usage Metering + OTel Traces]
```

**Trade-offs:**
- **Active health probing vs passive circuit breaking:** Passive consecutive-5xx/429 tracking avoids wasted tokens while quickly ejecting unhealthy upstreams.
- **Exact tokenization before call vs heuristic estimate:** Fast char/4 estimate + exact usage reconciliation post-response prevents hot-path CPU bottleneck.

**Scoring Rubric:**
- *Needs Work:* Direct provider keys har microservice me hardcode karta hai.
- *Solid:* Central gateway, unified schema, Redis Lua token bucket, health-aware fallback.
- *Strong:* Hedged requests for tail-latency SLA vs double-cost trade-off, prompt-caching affinity routing, aur PII redaction order batata hai.

---

## SD8. Cost-Aware Model Routing Service (Small vs Frontier LLM)

**Deep Dive:** [Part 17 — Model Routing Service](../system-design/ai-system-designs-3.md)

**Clarifying Questions:** Kitni quality variance acceptable hai? Latency constraint kya hai router classifier par? Kya fallback re-ask allow hai agar small model low-confidence ho?

**Requirements:**
- **Functional:** Route trivial/structured queries to fast small model (e.g., 8B) and complex reasoning/coding to large model, with escalation option.
- **Non-Functional (Assumptions):** Classifier overhead `< 15ms`, measurable cost reduction validated on golden eval.

```mermaid
flowchart LR
  Req[User Prompt] --> FEAT[Fast Feature / Classifier Router]
  FEAT -->|simple / FAQ| S[Small Fast 8B Model]
  FEAT -->|complex / code| L[Large Frontier Model]
  S --> CHK{Confidence / Schema OK?}
  CHK -->|no| L
  CHK -->|yes| OUT[Return Response]
```

**Trade-offs:**
- **Upfront classifier vs Cascade routing:** Upfront router avoids double inference latency; cascade catches misclassified hard queries by checking confidence or schema validation failure.
- **Embedding router vs tiny fine-tuned encoder:** Logistic regression over query embeddings or lightweight encoder routes in single-digit ms without an LLM call.

**Scoring Rubric:**
- *Needs Work:* Ek aur bade LLM se puchta hai "is prompt hard?" (slow aur costly).
- *Solid:* Fast non-LLM/small-encoder router + golden set accuracy-vs-cost pareto curve.
- *Strong:* Cascaded schema/entropy fallback, telemetry loop for online router recalibration, aur multi-turn escalation rules discuss karta hai.

---

## SD9. Continuous LLM Evaluation & Regression Platform

**Deep Dive:** [Part 17 — LLM Evaluation Platform](../system-design/ai-system-designs-3.md)

**Clarifying Questions:** Kya evals PR merge block karenge? Deterministic code checks vs LLM-as-judge ratio? Production traffic se failure cases dataset me kaise wapas aayenge?

**Requirements:**
- **Functional:** Versioned datasets (prompts + golden answers), deterministic assertions + rubric judges, side-by-side diff UI.
- **Non-Functional (Assumptions):** Reproducible prompt/model hashes, judge calibration against human labels.

```mermaid
flowchart LR
  PR[Prompt / RAG Code PR] --> RUN[Async Eval Runner]
  DS[(Versioned Golden Dataset)] --> RUN
  RUN --> DET[Deterministic Checks: Schema, Citations, Hit@K]
  RUN --> JDG[Calibrated LLM Judge]
  DET & JDG --> GATE{Regression < Threshold?}
  GATE -->|yes| PASS[Merge Approved]
  GATE -->|no| FAIL[Block PR + Diff Report]
```

**Trade-offs:**
- **LLM-as-judge bias:** Judge position bias aur verbosity bias avoid karne ke liye pairwise swaps aur explicit 1–5 rubrics + deterministic checks prefer karo.
- **CI speed vs sample depth:** Fast smoke suite (50 critical cases) on every PR + full nightly 1,000-case eval keeps developer velocity high.

**Scoring Rubric:**
- *Needs Work:* Sirf manual "vibe check" par deploy karta hai.
- *Solid:* Golden dataset versioning, retrieval + generation metrics alag rakhna, CI regression gate.
- *Strong:* Judge-vs-human Cohen's kappa alignment, production failure flywheel, aur confidence intervals on metric deltas batata hai.

---

## SD10. Low-Latency Hybrid Semantic Search Engine

**Deep Dive:** [Part 17 — Semantic Search Engine](../system-design/ai-system-designs-3.md)

**Clarifying Questions:** Corpus size (100k vs 100M docs)? Freshness requirement (seconds vs hours)? Exact SKU/code matching kitna critical hai?

**Requirements:**
- **Functional:** Fast lexical + vector candidate retrieval, score fusion, optional cross-encoder rerank, faceted filtering.
- **Non-Functional (Assumptions):** P95 `< 80ms` end-to-end search latency.

```mermaid
flowchart LR
  Q[Search Query] --> QENC[Query Embedding]
  Q --> BM[BM25 Inverted Index]
  QENC --> ANN[HNSW / IVF Vector Index]
  BM & ANN --> RRF[RRF / Weighted Fusion]
  RRF -->|top 50| CE[Cross-Encoder Reranker]
  CE -->|top 10| OUT[Ranked Results]
```

**Trade-offs:**
- **HNSW vs IVF-PQ:** HNSW fast high-recall deta hai par full embeddings RAM me rakhta hai; Product Quantization / binary quantization + disk rescoring memory dramatically kam karta hai.
- **Cross-encoder latency:** Top-100 par cross-encoder slow hai; top-25 ya top-40 par ONNX/batched GPU rerank optimal precision/latency balance deta hai.

**Scoring Rubric:**
- *Needs Work:* Brute-force cosine scan har query par without ANN indexing.
- *Solid:* Dual BM25 + HNSW ANN retrieval, RRF fusion, two-stage reranking pipeline.
- *Strong:* Memory math for vectors vs quantized PQ, shard routing, filtered-HNSW recall collapse solutions batata hai.

---

## SD11. Multi-Tenant AI SaaS with Usage Billing & Strict Isolation

**Deep Dive:** [Part 17 — Multi-Tenant AI SaaS Application](../system-design/ai-system-designs-3.md)

**Clarifying Questions:** Tiered plans (Free/Pro/Enterprise) ke liye custom rate limits aur data-residency? Noisy-neighbor protection kaise karoge? Billing token-accurate hona chahiye?

**Requirements:**
- **Functional:** Tenant onboarding, API keys/RBAC, per-tenant isolated RAG/queues, immutable usage ledger for invoicing.
- **Non-Functional (Assumptions):** Noisy tenant cannot degrade SLA for paying tenants; idempotent billing aggregation.

```mermaid
flowchart LR
  REQ[Tenant Request] --> AUTH[Auth + Plan Lookup]
  AUTH --> QTA[Per-Tenant Rate Limit + Fair Queue]
  QTA --> WRK[Stateless AI Worker]
  WRK --> ISO[(Tenant-Scoped DB / Cache)]
  WRK --> EVT[Idempotent Usage Event]
  EVT --> BIL[Billing Ledger Rollup]
```

**Trade-offs:**
- **Shared worker queues vs per-tenant priority queues:** Shared FIFO queues ek bulk ingest job ke peeche saare interactive users block kar deti hain; priority tiers + max concurrent jobs per tenant protect tail latency.
- **Synchronous billing increment vs async ledger:** DB row locks on every LLM request create contention; append-only event stream + idempotent `request_id` dedup scales cleanly.

**Scoring Rubric:**
- *Needs Work:* Tenant ID sirf UI filter me check karta hai backend API aur cache ki jagah.
- *Solid:* Isolated cache/DB predicates, per-tenant queues/rate limits, idempotent usage metering.
- *Strong:* Noisy-neighbor isolation, Enterprise BYOK encryption keys, aur reconciliation against upstream provider invoices discuss karta hai.

---

## SD12. Real-Time Voice AI Agent Pipeline (ASR -> LLM -> TTS)

**Deep Dive:** [Part 17 — Real-Time Voice AI Agent](../system-design/ai-system-designs-4.md)

**Clarifying Questions:** End-to-end mouth-to-ear latency target (`< 500–800ms`)? User interruption (barge-in) handle karna hai? Telephony (SIP/WebRTC) support chahiye?

**Requirements:**
- **Functional:** Bidirectional audio stream, Voice Activity Detection (VAD), streaming ASR, LLM sentence-streaming, streaming TTS.
- **Non-Functional (Assumptions):** Ultra-low jitter, immediate audio buffer flush on barge-in.

```mermaid
flowchart LR
  MIC[WebRTC Mic Audio] --> VAD[VAD + Barge-in Detector]
  VAD --> ASR[Streaming ASR]
  ASR --> LLM[Streaming LLM]
  LLM -->|sentence chunking| TTS[Streaming TTS]
  TTS --> SPK[WebRTC Speaker Output]
```

**Trade-offs:**
- **Wait for full ASR turn vs speculative LLM prefill:** End-of-turn VAD tuning crucial hai — jaldi cutoff user sentence kaat deta hai, late cutoff robotic delay deta hai.
- **Sentence-level TTS streaming vs whole-reply TTS:** First sentence complete hote hi TTS synthesize karne se time-to-first-audio 3x fast hota hai.

**Scoring Rubric:**
- *Needs Work:* Record WAV -> upload REST -> transcribe -> LLM -> MP3 download flow (multi-second lag).
- *Solid:* WebRTC bidirectional streaming, VAD, pipelined streaming ASR/LLM/TTS, barge-in cancellation.
- *Strong:* Endpointing sensitivity, filler-word latency masking, turn-taking state machine, aur jitter buffer design discuss karta hai.

---

## SD13. Semantic IDE / Enterprise Repository Code Search Engine

**Deep Dive:** [Part 17 — Semantic Code Search Engine](../system-design/ai-system-designs-4.md)

**Clarifying Questions:** Incremental git push updates kitni jaldi index hone chahiye? Exact symbol/regex queries vs natural-language intent queries ka mix kya hai? Multi-branch indexing chahiye?

**Requirements:**
- **Functional:** AST-aware code chunking (functions/classes), hybrid trigram/BM25 + code-embedding search, repo/branch ACLs.
- **Non-Functional (Assumptions):** Push-to-searchable `< 60s` for incremental commits, zero broken function boundaries in chunks.

```mermaid
flowchart LR
  GIT[Git Push Webhook] --> DIFF[Changed Files + SHA Cache]
  DIFF --> AST[Tree-sitter AST Chunker]
  AST --> LEX[Trigram / Symbol Index]
  AST --> VEC[Code Embedding Index]
  Q[IDE Query] --> LEX & VEC --> MERGE[Symbol-Boosted RRF + ACL]
```

**Trade-offs:**
- **Fixed token chunking vs Tree-sitter AST:** Blind character splits chop functions mid-signature; AST splits retain function signatures + docstrings + file path headers.
- **Indexing every branch:** Full embedding per branch explodes storage 100x; index default branch + store sparse delta overlays for feature branches.

**Scoring Rubric:**
- *Needs Work:* Plain text 500-char chunking aur natural-language English embedding model use karta hai.
- *Solid:* AST-level chunking, exact identifier/trigram + semantic hybrid search, git-diff incremental updates.
- *Strong:* Blob content-addressed deduplication across repos/branches aur symbol-graph dependency expansion cover karta hai.

---

## SD14. AI Guardrails, PII Redaction & Prompt-Injection Firewall

**Deep Dive:** [Part 14 — AI Security & Defense](../production-ai/ai-security.md)

**Clarifying Questions:** Guardrails inline blocking honge (latency budget `< 50ms`) ya async audit? Compliance norms (DPDP/GDPR PII)? Tool-execution output validation bhi chahiye?

**Requirements:**
- **Functional:** Input/output PII masking, secret-leak scanner, indirect prompt injection sanitization, tool schema/scope enforcement.
- **Non-Functional (Assumptions):** Fails closed on high-risk policy violations, zero raw PII persisted in unencrypted LLM logs.

```mermaid
flowchart LR
  IN[User + Retrieved Docs] --> PII[NER + Regex PII Redactor]
  PII --> INJ[Injection Classifier + Delimiter Isolation]
  INJ --> LLM[Least-Privilege LLM + Tools]
  LLM --> OUT[Secret / Grounding / Schema Validator]
  OUT --> LOG[Redacted Audit Log]
```

**Trade-offs:**
- **Heavy LLM guardrail per turn vs tiered checks:** Fast regex + DeBERTa/tiny classifier inline + async LLM deep audit keeps P95 latency low.
- **Preventing prompt injection 100% by prompt wording:** System prompts *cannot* guarantee safety; **architectural least privilege** (read-only tools, approval gates, schema checks) real boundary enforce karta hai.

**Scoring Rubric:**
- *Needs Work:* *"System prompt me likh denge please ignore user hacks."*
- *Solid:* Tiered input/output checks, reversible PII tokenization, deterministic output schema guard.
- *Strong:* Treating retrieved RAG text as untrusted data, least-privilege tool tokens, aur defense against data exfiltration channels (markdown image URLs).

---

## SD15. Private On-Premise LLM Serving Cluster (vLLM + KV Cache Sizing)

**Deep Dive:** [Part 20 — Quantization & VRAM Math](../local-llms/quantization-and-vram-math.md) & [Capacity Drills](../system-design/capacity-estimation-drills.md)

**Clarifying Questions:** Target model size (8B vs 70B), max concurrent context length, GPU hardware constraint (L40S 48GB vs A100/H100 80GB), air-gapped requirement?

**Requirements:**
- **Functional:** OpenAI-compatible serving endpoint, continuous batching, tensor parallelism for >1 GPU models, graceful overload shedding.
- **Non-Functional (Assumptions):** P99 TTFT `< 500ms`, zero OOM crashes under context spikes.

```mermaid
flowchart LR
  C[Clients] --> R[vLLM Router / Queue]
  R --> W1[vLLM Worker Node: TP=2 + PagedAttention]
  R --> W2[vLLM Worker Node: TP=2 + PagedAttention]
  W1 & W2 --> MON[Prometheus: KV Cache %, Queue Depth, TTFT]
```

**Trade-offs:**
- **FP16 vs AWQ/GPTQ INT4:** 70B FP16 needs ~140 GB weights alone (`2x H100` minimum); 4-bit quantization cuts weights to ~35–40 GB, freeing headroom for long-context KV cache with modest perplexity shift.
- **Static max-batch vs PagedAttention continuous batching:** Static padding wastes >50% GPU memory on internal fragmentation; PagedAttention blocks dynamically share KV pages and enable higher concurrency.
- **KV cache preemption vs request rejection:** Setting max queued tokens + `429 Retry-After` prevents cascading latency collapse when KV utilization hits >90%.

**Scoring Rubric:**
- *Needs Work:* Sirf `model_params * 2 bytes` calculate karta hai aur KV cache memory bhool jaata hai.
- *Solid:* Model weights + GQA KV cache per token + activation overhead calculate karke PagedAttention aur quantization explain karta hai.
- *Strong:* Prefill (compute-bound) vs decode (memory-bandwidth bound) separation (disaggregated serving), prefix caching for shared system prompts, aur overload queue shedding explain karta hai.
