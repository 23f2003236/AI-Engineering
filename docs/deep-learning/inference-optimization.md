---
title: LLM Inference Optimization
description: Prefill vs Decode phases, KV-cache memory math, GQA/MQA, quantization, PagedAttention, and continuous batching concepts.
tags: [deep-learning, llm, performance]
status: evergreen
difficulty: advanced
---

# ⚡ LLM Inference Optimization — Prefill, Decode, KV-Cache & Batching

## 1. Problem Pehle
LLM training compute-bound hai, lekin **LLM serving (decode)** mostly **memory-bandwidth bound** hota hai! Agar 100 users ek saath stream kar rahe hon to bina KV-cache reuse, GQA, aur continuous batching ke GPU 10% utilized rehta hai aur TTFT seconds me chala jaata hai.

## 2. Prefill vs Decode + KV-Cache Math
- **Prefill (compute-bound):** Prompt ke saare tokens parallel me process hote hain → sets **TTFT** (Time To First Token).
- **Decode (memory-bandwidth bound):** Ek-ek naya token sequentially generate hota hai → sets **TPOT / tok/s** (har step par poore model weights + KV-cache HBM se load hote hain!).
- **KV-Cache Size Formula (FP16 = 2 bytes):**
  $$\text{KV Bytes} = 2 \times n_{\text{layers}} \times n_{\text{kv\_heads}} \times d_{\text{head}} \times \text{seq\_len} \times \text{batch} \times 2$$
- **GQA (Grouped-Query Attention):** Multiple query heads ek KV head share karte hain → KV-cache RAM 4×–8× kam hota hai!
- **PagedAttention & Continuous Batching (vLLM):** Static padding waste khatam karke KV-cache virtual memory pages me allocate hota hai aur finished requests turant replace ho jaati hain (iteration-level scheduling).

```mermaid
flowchart LR
    Prompt["User Prompt (Prefill: parallel)"] --> KV[("Paged KV-Cache\n(Blocks in GPU VRAM)")]
    KV --> Dec["Decode Loop (token-by-token)"]
    Dec -->|"EOS / max_tokens"| Slot["Continuous Batcher Frees Slot Immediately"]
```

## 3. Hands-on Code (KV-Cache VRAM Calculator)

```python
def kv_cache_gb(layers: int, kv_heads: int, head_dim: int, seq_len: int, batch: int, dtype_bytes: int = 2) -> float:
    total_bytes = 2 * layers * kv_heads * head_dim * seq_len * batch * dtype_bytes
    return total_bytes / (1024 ** 3)

if __name__ == "__main__":
    # Example: 32 layers, 8 GQA kv_heads, 128 head_dim, 8192 context, batch=16, FP16
    print(f"KV Cache VRAM (GQA-8): {kv_cache_gb(32, 8, 128, 8192, 16):.2f} GB")
    # Compare MHA (32 kv_heads):
    print(f"KV Cache VRAM (MHA-32): {kv_cache_gb(32, 32, 128, 8192, 16):.2f} GB")
```

## 4. Interview Q&A

**Q1. Prefill aur Decode phase me hardware bottleneck alag kyun hota hai?**
*Answer:* Prefill saare input tokens par large matrix-matrix multiplications karta hai (compute-bound). Decode sirf 1 token per request ke liye poore weights HBM memory se stream karta hai (memory-bandwidth bound).

**Q2. Continuous batching static batching se 5–10× higher throughput kyun deta hai?**
*Answer:* Static batching me short requests ko longest request finish hone tak wait karna padta hai; continuous batching har decode iteration me completed sequences ko remove karke naye incoming requests insert karta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Inference Optimization Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "GQA (Grouped-Query Attention) LLM serving me sabse bada kya benefit deta hai?",
        "options": ["KV-cache memory aur memory-bandwidth load dramatically kam karta hai", "Training dataset double karta hai", "Tokenizer vocabulary badhata hai"],
        "answer": 0,
        "explain": "Multiple query heads ke beech K/V heads share karne se KV-cache footprint 4x-8x ghat jaata hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Transformers](transformers.md) · [LLM Fundamentals](llm-fundamentals.md) · [Quantization & VRAM Math](../local-llms/quantization-and-vram-math.md)
