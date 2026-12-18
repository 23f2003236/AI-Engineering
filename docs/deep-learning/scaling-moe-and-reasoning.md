---
title: Scaling, Mixture-of-Experts (MoE) & Reasoning Models
description: Chinchilla scaling intuition, Sparse Mixture-of-Experts routing, and test-time compute in reasoning models.
tags: [deep-learning, llm]
status: evergreen
difficulty: intermediate
---

# 🧠 Scaling, MoE & Reasoning Models

## 1. Problem Pehle
Dense 400B parameter models har token par saare 400B weights multiply karte hain — bahut slow aur expensive. Modern models teen leaps par chalte hain: **Scaling Laws**, **Sparse Mixture-of-Experts (MoE)**, aur **Test-Time Compute (Reasoning)**.

## 2. Core Concepts
- **Mixture-of-Experts (MoE):** FFN layer ko $E$ expert MLPs me split karte hain (e.g. 8–64 experts) aur ek tiny router network har token ke liye sirf **top-k** (e.g. 2) experts activate karta hai. Result: high total parameter capacity, par active FLOPs/latency chhote model jaisi! (Memory footprint abhi bhi total weights jitna lagta hai!)
- **Reasoning Models (Test-Time Compute):** Simple queries ke bajaye hard math/coding/planning me model pehle hidden/visible thinking tokens (`reasoning_content`) generate karta hai taaki complex multi-step errors self-correct ho sakein.
- **Engineering Gotcha (Verified on NVIDIA NIM 2026-12-18):** Reasoning models par `max_tokens` chhota rakhne par budget thinking tokens me kharch ho kar `content` `None` aa sakta hai!

```mermaid
flowchart LR
    Tok["Input Token"] --> Router["MoE Router (Top-2)"]
    Router --> E1["Expert 2 (Active)"]
    Router --> E2["Expert 7 (Active)"]
    Router -.->|"Inactive"| E3["Other Experts (0 FLOPs)"]
    E1 & E2 --> Out["Weighted Sum Output"]
```

## 3. Hands-on Code (Minimal MoE Top-2 Router Simulation)

```python
def moe_route(token_scores: list[float], top_k: int = 2) -> list[tuple[int, float]]:
    indexed = sorted(enumerate(token_scores), key=lambda x: -x[1])[:top_k]
    total = sum(abs(s) for _, s in indexed) or 1.0
    return [(idx, round(abs(s) / total, 3)) for idx, s in indexed]

if __name__ == "__main__":
    print("Active experts (id, weight):", moe_route([0.1, 2.4, 0.3, 1.8, 0.05], top_k=2))
```

## 4. Interview Q&A

**Q1. MoE model `30B-A3B` (30B total, 3B active) ka practical tradeoff kya hai?**
*Answer:* Inference compute/speed ~3B dense model jaisi fast hoti hai, lekin poore 30B weights VRAM me hold karne padte hain. Multi-GPU serving me sparse expert routing all-to-all network communication bhi badhata hai, isliye small batches par dense small models kabhi lower latency dete hain.

**Q2. Har product endpoint par reasoning model kyun nahi lagana chahiye?**
*Answer:* Test-time thinking extra tokens aur latency (seconds) add karta hai; simple classification/extraction fast direct models par aur hard planning reasoning models par route karni chahiye. Cost aur p95 latency dono budget blast ho jaate hain; intent router use karke reasoning sirf complex code/analysis branch par chalao.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="MoE & Reasoning Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Sparse MoE model (e.g., 30B total / 3B active) ka GPU VRAM requirement kis par depend karta hai?",
        "options": ["Total parameters (30B) par, kyunki koi bhi expert route ho sakta hai", "Sirf active parameters (3B) par", "Sirf tokenizer size par"],
        "answer": 0,
        "explain": "Har token different experts activate kar sakta hai, isliye saare weights VRAM me load rehne padte hain."
      }
    ]
  }
  </script>
</div>

**Related:** [Transformers](transformers.md) · [Inference Optimization](inference-optimization.md) · [Model Routing](../generative-ai/multimodal-and-routing.md)
