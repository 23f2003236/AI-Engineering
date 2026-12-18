---
title: Evals-Driven Development (EDD)
description: Building golden regression suites, deterministic checks, bias-controlled LLM-as-judge rubrics, and CI PR gates for AI apps.
tags: [evals, production, testing]
status: evergreen
difficulty: intermediate
---

# 📊 Evals-Driven Development (EDD) — Vibes Nahi, Metrics Se Ship Karo

## 1. Problem Pehle
Prompt change karne par 3 sample queries manually chat me chala kar "looks good!" bol dena sabse bada production bug machine hai — ek edge case improve hota hai aur 10 purane cases silently toot jaate hain! **EDD** TDD ka AI version hai: har bug fix golden dataset me ek test case add karta hai.

## 2. Three Evaluation Tiers
1. **Tier 1 — Deterministic Code Checks (Free, <1s):** Schema valid? Citations `[1]` exist in retrieved chunks? Unanswerable query refused?
2. **Tier 2 — Retrieval Metrics (Golden Set):** `hit@k`, `MRR`, `nDCG` (Project 04 `prod_rag.eval` dekho!).
3. **Tier 3 — LLM-as-Judge (Calibration + Bias Control):** Explicit 1–5 rubric + **position swap** (A vs B aur B vs A dono run karo taaki judge position bias na kare!).

```mermaid
flowchart LR
    Bug["Prod Bug Found"] --> Add["Add Case to data/golden_set.json"]
    Add --> Edit["Update Prompt / Retrieval / Chunking"]
    Edit --> Run["Run Offline Eval Gate"]
    Run -->|"Pass & No Regression"| Ship["Merge PR"]
    Run -->|"Regression"| Fix["Iterate"]
```

## 3. Hands-on Code (Deterministic Regression Gate)

```python
def regression_gate(baseline: dict[str, float], candidate: dict[str, float], max_drop: float = 0.02) -> bool:
    for metric in ("hit_rate", "refusal_accuracy"):
        if candidate[metric] < baseline[metric] - max_drop:
            return False
    return True

if __name__ == "__main__":
    print("Gate pass?", regression_gate({"hit_rate": 0.90, "refusal_accuracy": 1.0}, {"hit_rate": 0.92, "refusal_accuracy": 1.0}))
```

## 4. Interview Q&A

**Q1. LLM-as-Judge ke 3 common biases aur unke fixes kya hain?**
*Answer:* (1) Position bias → A/B order swap karke dono run average karo; (2) Verbosity bias → explicit rubric penalty for fluff; (3) Self-preference → different judge model + human-labeled calibration check.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Evals Driven Dev Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Pairwise LLM-as-Judge evaluation me position bias hatane ka standard tarika kya hai?",
        "options": ["(A, B) aur (B, A) dono orders evaluate karke aggregate karna", "Hamesha longer response ko win dena", "Temperature=2.0 set karna"],
        "answer": 0,
        "explain": "Order swapping detects and neutralizes preference for the first or second candidate."
      }
    ]
  }
  </script>
</div>

**Related:** [RAG Evaluation](../rag/evaluation-production.md) · [Evals Part 22](../evals/index.md) · [Project 04](../projects/04-production-rag.md)
