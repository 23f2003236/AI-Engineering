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
*Answer:* DPO separate reward model training aur unstable online PPO sampling loops ko eliminate karta hai — kam VRAM, simpler code, aur stable convergence deta hai. Trade-off yeh hai ki DPO off-policy static preference pairs par chalta hai, isliye data distribution model outputs se stale hone par iterative online DPO / GRPO better rehta hai.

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

## Flashcard Interview Q&As (Deep Review)

**Q2. DPO me `(prompt, chosen, rejected)` preference pairs collect karte waqt length bias kya bug paida karta hai?**
*Answer:* Agar saare `chosen` answers lambe aur verbose hon jabki `rejected` short hon toh DPO model redundant fluff generate karne lagta hai — equal-length ya concise-chosen pairs curate karna zaroori hai. `[tags: fine-tuning, dpo]`

**Q3. DPO `beta` hyperparameter (`0.05` vs `0.5`) KL divergence aur model drift ko kaise control karta hai?**
*Answer:* Chhota `beta` policy ko reference model se aggressively move karke strong style/preference shift deta hai par instability risk laata hai; bada `beta` reference weights ke kareeb safe anchor rakhta hai. `[tags: fine-tuning, dpo]`

**Q4. SFT ke bina seedha DPO run karne par training aksar poorly kyun perform karti hai?**
*Answer:* DPO base pretraining probabilities par log-ratio optimize karta hai — agar desired output style/format reference model ki natural distribution me bahut rare ho toh gradients weak aur noisy rehte hain; pehle SFT warm-start standard hai. `[tags: fine-tuning, alignment]`

**Q5. Online preference algorithms (ORPO / Iterative DPO / GRPO) static offline DPO pairs se kis case me better hain?**
*Answer:* Jaise-jaise policy update hoti hai static dataset old model ki purani mistakes penalize karta rehta hai instead of naye model ke actual failure modes par focus karne ke — GRPO/verifiable rewards coding aur math me shine karte hain. `[tags: fine-tuning, rl]`

**Q6. Preference labeling me 'subtle factual hallucination' (`rejected` fluent dikhe par ek number galat ho) itna valuable kyun hai?**
*Answer:* Completely broken gibberish rejected pairs model ko kuch naya nahi sikhate; near-miss pairs jahan chosen aur rejected me sirf ek key fact/citation error ho exact grounded behavior sharpen karte hain. `[tags: fine-tuning, data]`

**Q7. Multi-adapter LoRA serving (`vLLM --enable-lora`) alag teams ya fine-tuned tasks ke liye infra cost kaise bachata hai?**
*Answer:* 10 alag 8B full models load karne ke bajay ek shared base model VRAM me rakh kar per-request lightweight LoRA adapters dynamically hot-swap hote hain with minimal extra memory overhead. `[tags: fine-tuning, serving]`
