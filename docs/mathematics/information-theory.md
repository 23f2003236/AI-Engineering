---
title: Information Theory for LLMs
description: Entropy, Cross-Entropy Loss, KL Divergence, and Perplexity explained from first principles with Python demos.
tags: [mathematics, deep-learning, llm]
status: evergreen
difficulty: intermediate
---

# 📐 Information Theory — Entropy, Cross-Entropy & Perplexity

## 1. Problem Pehle
Har LLM training loop ka core loss function **Cross-Entropy** hota hai, aur model quality **Perplexity** se measure hoti hai. In formulas ko ratne ke bajaye intuit karne ke liye Information Theory samajhna zaroori hai.

## 2. Core Concepts & Math
- **Surprise / Self-Information:** $I(x) = -\log_2 P(x)$. Rare event = zyada surprise!
- **Entropy $H(P)$:** Average surprise of distribution $P$: $H(P) = -\sum P(x)\log P(x)$. Uniform coin = max entropy (1 bit); deterministic coin = 0 bits.
- **Cross-Entropy $H(P, Q)$:** Jab true distribution $P$ ho par model prediction $Q$ ho, kitne bits lagte hain: $H(P, Q) = -\sum P(x)\log Q(x)$. Next-token prediction me $P$ one-hot true token hai, isliye loss sirf $-\log Q(\text{true\_token})$ ban jaata hai!
- **KL Divergence:** $D_{KL}(P \parallel Q) = H(P, Q) - H(P)$ — alignment (RLHF/DPO) me reference model se door jaane par penalty isi se lagti hai!
- **Perplexity:** $PPL = \exp(H(P, Q))$ — "model har step par kitne equally-likely tokens me confused hai".

```mermaid
flowchart LR
    Logits["Model Logits"] --> Softmax["Predicted Prob Q"]
    True["True Next Token P"] --> CE["Cross-Entropy Loss = -log Q(true)"]
    CE --> PPL["Perplexity = exp(Loss)"]
```

## 3. Hands-on Code (Runnable)

```python
import math

def cross_entropy(probs: list[float], target_idx: int) -> float:
    return -math.log(max(probs[target_idx], 1e-12))

def kl_divergence(p: list[float], q: list[float]) -> float:
    return sum(pi * math.log(pi / max(qi, 1e-12)) for pi, qi in zip(p, q) if pi > 0)

if __name__ == "__main__":
    confident_loss = cross_entropy([0.85, 0.10, 0.05], 0)
    confused_loss = cross_entropy([0.34, 0.33, 0.33], 0)
    print(f"Confident loss={confident_loss:.3f} PPL={math.exp(confident_loss):.2f}")
    print(f"Confused  loss={confused_loss:.3f} PPL={math.exp(confused_loss):.2f}")
    print(f"KL(P||Q)={kl_divergence([0.7, 0.3], [0.5, 0.5]):.4f}")
```

## 4. Interview Q&A

**Q1. LLM training me MSE ke bajaye Cross-Entropy loss kyun use karte hain?**
*Answer:* Next-token prediction classification over vocabulary hai; cross-entropy predicted probabilities par strong gradient deta hai jab confident wrong prediction ho, jabki MSE softmax ke saath saturate ho jaata hai.

**Q2. RLHF/DPO me KL divergence penalty kyun rakhte hain?**
*Answer:* Taaki fine-tuned policy reward-hacking karke reference base model ki language coherence aur knowledge se bahut door drift na kare. Penalty `beta` kam rakhne par model degenerate repetitive phrases se reward hack kar sakta hai; bahut high rakhne par alignment shift seekhna slow ho jaata hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Information Theory Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Agar kisi language model ka average cross-entropy loss 1.0 nats hai, to Perplexity kya hogi?",
        "options": ["e^1 ≈ 2.72", "1.0", "0.37"],
        "answer": 0,
        "explain": "Perplexity = exp(cross_entropy_loss)."
      }
    ]
  }
  </script>
</div>

**Related:** [Probability & Statistics](probability-statistics.md) · [Neural Networks](../deep-learning/neural-networks.md) · [LLM Fundamentals](../deep-learning/llm-fundamentals.md)
