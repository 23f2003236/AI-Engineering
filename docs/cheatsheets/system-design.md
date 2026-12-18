---
title: AI System Design Cheatsheet
tags: [cheatsheet, system-design, interview]
---
# 🏛️ AI System Design Interview Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

**45-Min Script:** Clarify (5m) → Capacity Math (5m) → High-Level Architecture (10m) → Deep Dives (15m) → Bottlenecks, Security & Tradeoffs (10m).

```text
Quick Back-of-Envelope Numbers:
- 1 day = 86,400 s ≈ 10^5 s  |  1M req/day ≈ 12 req/s avg (peak ~3× = 36 QPS)
- 1M vectors × 768 dims × 4 B (fp32) ≈ 3 GB RAM (fp16 ≈ 1.5 GB; int8 ≈ 750 MB)
- SSE Token Streaming: ~40–60 tok/s per user; disable proxy buffering (nginx X-Accel-Buffering: no)
```

| Bottleneck | Fix |
|---|---|
| Slow ingestion blocking API | Queue (Kafka/SQS) + async workers + DLQ |
| Upstream LLM 429 / outage | Redis TPM/RPM Lua limiter + circuit breaker + fallback model |
| Repeated LLM cost | Exact hash cache (scoped by `tenant_id`!) + complexity router |
| Cross-tenant vector leak | Server-derived `tenant_id` + Postgres RLS + filtered HNSW |
