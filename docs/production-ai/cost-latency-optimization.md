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
*Answer:* Prefill (input) parallel matrix multiplication hai, jabki decode (output) step-by-step memory-bandwidth bound sequential generation hai jo GPU slot aur KV-cache lamba time hold karta hai. Prompt caching se input token cost aur kam hoti hai, isliye structured concise output schemas aur bounded `max_tokens` total API bill ghatane ka fastest tareeka hai.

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

## Flashcard Interview Q&As (Deep Review)

**Q2. Semantic caching (`cosine >= 0.95`) exact-hash caching se powerful hone ke saath kya hidden danger laata hai?**
*Answer:* Cosine similarity numeric/negation flips ('Q1 2025 revenue' vs 'Q2 2025 revenue' ya 'enable' vs 'disable') ko near-identical score de sakti hai; strict entity/metadata key guard ke bina semantic cache wrong answers serve kar sakta hai. `[tags: production, caching]`

**Q3. Streaming responses actual total compute time kam na karne par bhi user satisfaction kyun badhate hain?**
*Answer:* Humans reading speed (~5 tokens/sec) par pehle token (`TTFT < 500ms`) milte hi progress dikhti hai, jabki 6-second blank spinner par wait timeout ya drop-off feel deta hai — streaming perceived latency drastically kam karta hai. `[tags: production, streaming]`

**Q4. Batch API / offline async queues synchronous user traffic ke muqable cost 50% tak kaise ghatati hain?**
*Answer:* Bulk document summarization, nightly evals, aur embedding backfills off-peak SLA tolerances (hours) par batch endpoints ya low-priority queues me run karke peak GPU provisioning cost avoid karti hain. `[tags: production, cost]`

**Q5. Prompt compression aur concise few-shot pruning accuracy todne ke bina tokens kaise bachate hain?**
*Answer:* Verbose pleasantries, duplicate chunk headers, aur dead system boilerplate hatane se prefill latency + input spend girta hai, jise golden eval suite se validate karte hain ki reasoning drop nahi hui. `[tags: production, optimization]`

**Q6. Small vs Large model cascading (e.g. 8B draft -> 70B escalation) pareto frontier kaise improve karta hai?**
*Answer:* 80% structured classification aur simple FAQ 8B model fractions of a cent me solve karta hai; sirf low-confidence, schema-fail, ya multi-hop queries heavy frontier model par escalate hoti hain. `[tags: production, routing]`

**Q7. Context truncation naive tail-chopping se better priority packing kaise hoti hai?**
*Answer:* System instructions, current question, aur top-2 reranked chunks protected slots me rakho aur sirf lowest-score tail evidence ya oldest chat turns drop karo taaki critical constraints kabhi na katein. `[tags: production, architecture]`

**Q8. Connection pooling aur HTTP/2 keep-alive cross-region LLM gateway latency kaise kam karte hain?**
*Answer:* Repeated cold HTTPS handshakes har call par `50–150ms` RTT jodne ke saath socket exhaustion laate hain; shared app-lifespan `httpx.AsyncClient` pool persistent TLS sessions reuse karta hai. `[tags: production, networking]`

**Q9. Token budget alerts aur per-tenant hard caps runaway agent loops ko billing disaster banne se kaise rokte hain?**
*Answer:* Soft alerts 70% quota par ops warn karte hain aur atomic Redis hard token limits `429 Quota Exceeded` return karke ek buggy infinite client loop ko poora monthly AWS/NIM budget drain karne se bachati hain. `[tags: production, cost]`
