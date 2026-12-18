---
title: Cost & Latency Optimization in Production AI
description: Systematic cost and p95 latency engineering via prompt trimming, semantic/exact caching, model routing, batching, and streaming.
tags: [production, performance, system-design]
status: evergreen
difficulty: intermediate
---

# ⚡ Production Cost & Latency Optimization Playbook

## 1. Problem Pehle
Prototype me 10 queries/day par `$0.05` kharch hota hai. Production me `100,000 queries/day` par unoptimized prompts, uncached repeated questions, aur oversized frontier models month end par `$15,000+` bill aur `6s` latency de sakte hain!

## 2. Five High-ROI Levers (Measured Order)
1. **Streaming (`SSE`):** Perceived TTFT `4s` se `350ms` ho jaati hai (total time same, UX 10× better!).
2. **Exact + Semantic Caching:** Exact hash cache (`T=0`) zero risk deta hai; high-threshold semantic cache (`cosine >= 0.96`) FAQ traffic ka 25–40% absorb karta hai.
3. **Complexity Model Routing:** 60–70% simple tasks fast/small models par route karo → ~50% direct token cost reduction.
4. **Prompt & Chunk Budget Trimming:** 10 bloated chunks ke bajaye reranked top-4 chunks bhejo; static system prompts start me rakh kar KV prefix caching unlock karo.
5. **Async Batching:** Non-real-time embeddings aur overnight evals hamesha batches (32–128) me run karo.

```mermaid
flowchart LR
    Req["Query"] --> C{"Exact / Semantic Cache?"}
    C -->|"Hit"| Fast["<5ms, $0"]
    C -->|"Miss"| Trim["Trim History + Rerank Top-4"]
    Trim --> Route["Route: Small vs Reasoning Model"]
    Route --> Stream["SSE Stream Response"]
```

## 3. Hands-on Code (Monthly LLM Cost Estimator)

```python
def estimate_monthly_usd(daily_reqs: int, avg_in_tok: int, avg_out_tok: int, in_per_1m: float, out_per_1m: float, cache_hit_rate: float = 0.0) -> float:
    billable_reqs = daily_reqs * 30 * (1.0 - cache_hit_rate)
    in_cost = (billable_reqs * avg_in_tok / 1_000_000) * in_per_1m
    out_cost = (billable_reqs * avg_out_tok / 1_000_000) * out_per_1m
    return round(in_cost + out_cost, 2)

if __name__ == "__main__":
    print("No cache  : $", estimate_monthly_usd(50_000, 1500, 300, 0.50, 1.50, 0.0))
    print("35% cached: $", estimate_monthly_usd(50_000, 1500, 300, 0.50, 1.50, 0.35))
```

## 4. Interview Q&A

**Q1. Output tokens input tokens se 3–5× zyada mehenge kyun hote hain?**
*Answer:* Prefill (input) parallel matrix multiplication hai, jabki decode (output) step-by-step memory-bandwidth bound sequential generation hai jo GPU slot aur KV-cache lamba time hold karta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Cost & Latency Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Output token generation cost kam karne ka fastest prompt-level lever kya hai?",
        "options": ["Strict max_tokens + concise JSON/bullet instructions", "temperature=1.8 badhana", "System prompt 3x repeat karna"],
        "answer": 0,
        "explain": "Output tokens sequential decode use karte hain aur input tokens se 3-5x mehenge hote hain."
      }
    ]
  }
  </script>
</div>

**Related:** [Context Engineering](../generative-ai/context-engineering-and-cost-optimization.md) · [Reliability & Observability](reliability-observability.md)
