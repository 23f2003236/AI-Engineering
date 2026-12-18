---
title: AI System Designs IV — Voice Agent, Image Gen, Notifications, Code Search & Agent Platform
description: Five complete production AI system designs (Designs 13-17) with requirements, capacity math, Mermaid architectures, bottlenecks, and tradeoffs.
tags: [system-design, interview, agents]
status: evergreen
difficulty: advanced
---

# 🏛️ AI System Designs IV — Voice AI, Image Pipeline, Notifications, Code Search & Agent SaaS

Yeh Part 17 ka fourth volume hai — [Designs 1–2](ai-system-designs.md), [Designs 3–6](ai-system-designs-2.md), aur [Designs 7–12](ai-system-designs-3.md) ke baad **5 additional modern AI designs** cover karta hai.

---

## 1. Design — Real-Time Voice AI Agent

- **Challenge:** End-to-end voice turn latency **< 800 ms** (VAD → STT → LLM → sentence-level TTS) + user barge-in cancellation!
- **Capacity:** 5,000 concurrent calls; 16 kHz PCM audio (~32 KB/s per leg) → ~160 MB/s media ingress.

```mermaid
flowchart LR
    User["Caller (WebRTC)"] <-->|"RTP Audio"| Media["Media Gateway + Silero VAD"]
    Media -->|"speech chunks"| STT["Streaming STT"]
    STT -->|"transcript"| LLM["Fast Streaming LLM"]
    LLM -->|"sentence chunks"| TTS["Streaming TTS"]
    TTS -->|"audio frames"| User
    Media -->|"barge-in detected"| Cancel["Cancel In-Flight LLM & Flush TTS Buffer"]
```

- **Key Decisions:** WebRTC over HTTP (UDP low jitter); sentence-boundary chunking so TTS starts speaking on sentence 1 before sentence 2 finishes generating; instant barge-in `AbortController` propagates across STT/LLM/TTS.

---

## 2. Design — Scalable Image Generation Pipeline

- **Challenge:** Diffusion inference takes 4–15 seconds per GPU (compute-heavy, cannot block HTTP workers) + NSFW safety filtering + CDN asset delivery.
- **Capacity:** 1M images/day (~12/s avg, 35/s peak); at 5 s/image → ~175 concurrent GPUs peak (autoscale + queue buffer).

```mermaid
flowchart LR
    Client["Client"] -->|"POST /v1/generate (202 job_id)"| API["FastAPI Gateway"]
    API --> Guard["Prompt Safety Classifier"]
    Guard --> Q["Priority Queue (Redis / SQS)"]
    Q --> GPU["GPU Worker Pool (Diffusion + Warm Weights)"]
    GPU --> Mod["Output Safety Filter"] --> S3[("Object Storage + CDN")]
    API <-->|"SSE / Webhook"| Client
```

- **Key Decisions:** Separate Priority Queues (interactive paid vs batch free); warm model weights on GPU; `202 Accepted` + signed CDN URLs; idempotent `request_id` prevents double billing on retries.

---

## 3. Design — Reliable AI Notification & Alerting System

- **Challenge:** Multi-channel delivery (Email, Slack, Push, Webhook) triggered by AI eval regressions, budget thresholds, or P1 outages — with deduplication, per-tenant quiet hours, and dead-letter recovery.

```mermaid
flowchart LR
    Src["Eval / Budget / Alert Producers"] --> Bus["Event Bus (Kafka)"]
    Bus --> Dedup["Dedupe + Throttling + Digest Engine"]
    Dedup --> Workers["Channel Workers (Email / Slack / Webhook)"]
    Workers -->|"5xx after retries"| DLQ["Dead-Letter Queue + Replay UI"]
```

- **Key Decisions:** Idempotent `event_id` prevents alert storms; exponential backoff + circuit breaker per Slack/webhook endpoint; digest batching merges 50 similar alerts into 1 summary.

---

## 4. Design — Semantic Code Search Engine (IDE / Enterprise Repos)

- **Challenge:** 100k repos, AST-aware chunking (split by function/class boundaries, not arbitrary 500 chars!), incremental git-commit indexing, and exact symbol + semantic search!

```mermaid
flowchart LR
    Push["Git Webhook (changed files only)"] --> AST["Tree-Sitter AST Chunker\n(functions, classes, docstrings)"]
    AST --> Dual["BM25 Symbol Index + Dense Code Embeddings"]
    Q["Query + Repo ACLs"] --> Hyb["ACL-Filtered Hybrid RRF + Rerank"]
```

- **Key Decisions:** Never index `.git/`, `node_modules/`, or minified bundles; diff-only re-indexing by file SHA; combine exact AST symbol trigram/BM25 match with code-tuned dense vectors.

---

## 5. Design — Multi-Tenant Autonomous Agent Platform

- **Challenge:** Thousands of orgs running stateful LangGraph + MCP workflows simultaneously — isolation, durable Postgres checkpoints, human approval pauses, and strict per-tenant token/tool budgets.

```mermaid
flowchart TB
    API["Gateway (JWT -> tenant_id)"] --> Q["Per-Tenant Fair Queue"]
    Q --> Exec["Stateless Agent Executors"]
    Exec <--> PG[("Postgres Checkpoints + RLS")]
    Exec --> MCP["MCP Policy Proxy (RBAC + Sandbox)"]
    Exec --> Budget["Atomic Redis Spend Ledger"]
```

- **Key Decisions:** Weighted fair queuing stops noisy neighbor orgs from starving small orgs; atomic pre-call budget reserve prevents runaway multi-agent loops; Postgres RLS enforces tenant isolation at DB layer.

## Interactive Quiz

<div class="atlas-quiz" data-title="AI System Designs IV Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Real-time Voice AI Agent me barge-in (user interrupts mid-sentence) handle karne ke liye kya design zaroori hai?",
        "options": ["VAD speech-start event par in-flight LLM stream aur TTS playback buffer turant cancel karna", "Poori audio file finish hone ka wait karna", "HTTP GET polling har 10s par"],
        "answer": 0,
        "explain": "Instant cancellation across STT->LLM->TTS prevents talking over the user."
      }
    ]
  }
  </script>
</div>

**Related:** [AI System Designs III](ai-system-designs-3.md) · [Capacity Estimation Drills](capacity-estimation-drills.md)
