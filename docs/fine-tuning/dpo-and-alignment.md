---
title: DPO & Alignment Basics
description: Why SFT isn't enough, RLHF vs Direct Preference Optimization (DPO), chosen vs rejected pairs, and alignment pitfalls.
tags: [fine-tuning, llm]
status: evergreen
difficulty: intermediate
---

# ⚖️ DPO & Preference Alignment Basics

## 1. Problem Pehle
SFT model ko batata hai *"yeh answer sahi format me hai"*, lekin ye nahi batata ki *"answer A answer B se zyada helpful aur safe hai"*. **Alignment** preference pairs `(prompt, chosen, rejected)` se model behaviour shape karta hai.

## 2. RLHF vs DPO
- **Classic RLHF (PPO):** (1) SFT → (2) Separate Reward Model train karo → (3) PPO loop se policy update with KL penalty. Complex, 4 models memory me!
- **DPO (Direct Preference Optimization):** Mathematical reparameterization se separate reward model ki zaroorat khatam — single supervised-like objective jo `chosen` ki log-prob badhata aur `rejected` ki ghatata hai relative to reference model!

```mermaid
flowchart LR
    Pair["(Prompt, Chosen, Rejected)"] --> Policy["Policy Model (Trainable)"]
    Pair --> Ref["Reference Model (Frozen KL Anchor)"]
    Policy & Ref --> Loss["DPO Loss (Push Chosen > Rejected)"]
```

## 3. Hands-on Code (DPO Margin Intuition)

```python
import math

def dpo_loss_intuition(logp_chosen: float, logp_rejected: float, ref_chosen: float, ref_rejected: float, beta: float = 0.1) -> float:
    pi_ratio = logp_chosen - logp_rejected
    ref_ratio = ref_chosen - ref_rejected
    margin = beta * (pi_ratio - ref_ratio)
    return round(-math.log(1.0 / (1.0 + math.exp(-margin))), 4)

if __name__ == "__main__":
    print("Good margin loss:", dpo_loss_intuition(-1.0, -4.0, -2.0, -2.0))
```

## 4. Interview Q&A

**Q1. DPO RLHF (PPO) ke muqable engineering me zyada popular kyun hua?**
*Answer:* DPO separate reward model training aur unstable online PPO sampling loops ko eliminate karta hai — kam VRAM, simpler code, aur stable convergence deta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="DPO Alignment Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "DPO dataset har training example me kya require karta hai?",
        "options": ["Prompt ke saath ek Chosen aur ek Rejected response pair", "Sirf unlabeled raw text", "SQL schema only"],
        "answer": 0,
        "explain": "Preference optimization contrasts preferred (chosen) vs dispreferred (rejected) outputs."
      }
    ]
  }
  </script>
</div>

**Related:** [LoRA & QLoRA](lora-qlora-peft.md) · [Information Theory](../mathematics/information-theory.md)
