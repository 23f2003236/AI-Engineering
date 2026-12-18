---
title: Capacity Estimation Drills for AI System Design
description: Back-of-the-envelope calculations for QPS, token bandwidth, vector RAM, KV-cache VRAM, and storage in AI interviews.
tags: [system-design, interview, performance]
status: evergreen
difficulty: intermediate
---

# 🧮 Capacity Estimation Drills — 5-Minute Interview Math

## 1. Problem Pehle
System design rounds me interviewer *"10M users ke liye kitni vector RAM aur kitne GPU/API tokens lagenge?"* poochta hai. Exact calculator nahi, **clean order-of-magnitude rounding** chahiye!

## 2. Cheat Constants
- `1 day = 86,400 s ≈ 10^5 s`
- `1M req/day ≈ 12 QPS avg`, Peak (~3×) `≈ 36 QPS`
- `1 vector (1536 dim, fp32) = 6 KB`; `fp16 = 3 KB`; `int8 = 1.5 KB`

## 3. Five Worked Drills
1. **Vector DB RAM:** `20M chunks × 1024 dims × 2 B (fp16) = 40 GB raw` → `× 1.5 HNSW overhead ≈ 60 GB RAM` (2 shards of 64 GB RAM nodes with replication).
2. **LLM Token Bandwidth:** `200 QPS peak × (1,000 in + 300 out)` = `260k tokens/sec ≈ 15.6M TPM` (needs multi-endpoint rate-limit quota pooling!).
3. **Chat Ledger Storage:** `10M msgs/day × 1 KB = 10 GB/day ≈ 3.65 TB/year`.
4. **Embedding Ingestion Throughput:** `100k PDFs × 20 chunks = 2M chunks`; at `2,000 chunks/sec` batch embedding → `~1,000 s ≈ 17 min`!

### Runnable Python Capacity Estimator

```python
def estimate_ai_system(
    daily_requests: int = 2_000_000,
    peak_multiplier: float = 3.0,
    avg_input_tokens: int = 1200,
    avg_output_tokens: int = 300,
    num_chunks: int = 20_000_000,
    embed_dim: int = 1024,
    bytes_per_float: int = 2,      # fp16
    hnsw_overhead: float = 1.5,
) -> dict[str, float]:
    avg_qps = daily_requests / 86_400
    peak_qps = avg_qps * peak_multiplier
    peak_tps = peak_qps * (avg_input_tokens + avg_output_tokens)
    peak_tpm = peak_tps * 60
    vector_raw_gb = (num_chunks * embed_dim * bytes_per_float) / (1024**3)
    vector_ram_gb = vector_raw_gb * hnsw_overhead
    yearly_chat_tb = (daily_requests * 1024 * 365) / (1024**4)
    return {
        "avg_qps": round(avg_qps, 2),
        "peak_qps": round(peak_qps, 2),
        "peak_tpm_millions": round(peak_tpm / 1e6, 2),
        "vector_raw_gb": round(vector_raw_gb, 2),
        "vector_ram_with_hnsw_gb": round(vector_ram_gb, 2),
        "yearly_ledger_tb": round(yearly_chat_tb, 2),
    }

est = estimate_ai_system()
print("System Capacity Estimate:", est)
assert est["vector_ram_with_hnsw_gb"] > est["vector_raw_gb"]
```

## 4. Interactive Quiz

<div class="atlas-quiz" data-title="Capacity Math Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "10 Million chunks with 1024-dim float16 embeddings ka raw vector size kitna hoga (HNSW overhead se pehle)?",
        "options": ["~20 GB (10M × 1024 × 2 bytes)", "~200 MB", "~2 TB"],
        "answer": 0,
        "explain": "1024 × 2 bytes ≈ 2 KB per vector; 10M × 2 KB ≈ 20 GB."
      }
    ]
  }
  </script>
</div>

**Related:** [System Design Fundamentals](fundamentals.md) · [AI System Designs III](ai-system-designs-3.md) · [AI System Designs IV](ai-system-designs-4.md)
