---
title: ML & AI System Design Round Guide
description: How to structure 45-minute AI system design rounds, common follow-ups, and anti-patterns to avoid.
tags: [interview, system-design]
status: evergreen
difficulty: intermediate
---

# 🏛️ ML & AI System Design Round — Delivery Script

1. **Clarify Scope (5m):** Functional flows, latency SLA (TTFT vs total), scale (DAU/QPS), data privacy/multi-tenancy.
2. **Back-of-the-Envelope Math (5m):** QPS, TPM token rate, vector RAM ([Capacity Drills](../system-design/capacity-estimation-drills.md)).
3. **High-Level Diagram (10m):** Client → Gateway → Cache → Retrieval/Agent → LLM → Async Usage/Evals.
4. **Deep Dives (15m):** Chunking + hybrid RRF, streaming backpressure, tenant isolation, fallback & eval gates.
5. **Failure Modes & Tradeoffs (10m):** What breaks at 10× scale? How do you monitor quality drift?

## Top Deep Dive Prompts to Practice
- [Design 1 & 2: ChatGPT Streaming + Enterprise RAG](../system-design/ai-system-designs.md)
- [Designs 3–6: Gateway, Ingestion, Research Agent, Multi-Agent](../system-design/ai-system-designs-2.md)
- [Designs 7–12: MCP, Router, Eval Platform, Search, Multi-Tenant SaaS](../system-design/ai-system-designs-3.md)
- [Designs 13–17: Voice AI, Image Pipeline, Alerts, Code Search, Agent Platform](../system-design/ai-system-designs-4.md)
