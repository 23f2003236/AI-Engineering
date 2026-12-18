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

## Flashcard Interview Q&As (Deep Review)

**Q2. Evals-Driven Development (EDD) prompt engineering aur feature shipping loop ko kaise discipline karta hai?**
*Answer:* Code/prompt edit se pehle 30–100 failing aur edge-case inputs ka golden dataset lock karo, baseline score record karo, aur sirf tab PR merge karo jab metric threshold improve ho without breaking existing slices. `[tags: evals, engineering]`

**Q3. Synthetic eval data use karte waqt 'benchmark overfitting / circular bias' kaise avoid karte hain?**
*Answer:* Real anonymized production edge-cases aur human-curated adversarial failures ko synthetic set me blend karo, aur generator model family se alag verifier logic ya human review pass lagao taaki blind spots na chhupein. `[tags: evals, datasets]`

**Q4. Deterministic assertions vs LLM-as-judge evals ka optimal split CI pipeline me kya hota hai?**
*Answer:* Pydantic schema, regex citation check, `hit@k`, latency, aur forbidden keyword rules 100% deterministic millisecond checks me rakho; sirf open-ended tone, helpfulness, aur nuanced faithfulness par LLM judge lagao. `[tags: evals, ci]`

**Q5. Production traffic se continuous eval flywheel kaise build karte hain?**
*Answer:* Thumbs-down clicks, high-latency outliers, fallback triggers, aur sampled zero-hit queries weekly triage queue me review hokar curated regression tests me convert hote hain taaki same bug dubara live na aaye. `[tags: evals, operations]`

**Q6. Metric tradeoffs: kab lower faithfulness ya higher refusal rate acceptable hoti hai?**
*Answer:* Medical/financial/enterprise bots me false answer se safe 'I don't know' refusal hazaaron guna better hai; creative brainstorming bots par thodi flexibility high recall ke saath chalti hai. `[tags: evals, metrics]`

**Q7. Eval suite slow aur costly hone par fast PR feedback vs comprehensive nightly coverage kaise balance karein?**
*Answer:* Har PR par critical 30–50 smoke cases + deterministic unit mocks (`<60s`), aur merge-to-main ya nightly schedule par full 500-case live eval + judge calibration chalao. `[tags: evals, devops]`

**Q8. Prompt regression report me aggregated average score kab engineers ko misguide karta hai?**
*Answer:* Average `4.2 -> 4.3` badhne par bhi multilingual ya security-refusal subgroup `4.5 -> 2.1` crash ho sakta hai — slice-by-slice stratified breakdown hamesha alert gate me check karo. `[tags: evals, metrics]`

**Q9. Versioned datasets aur immutable model/prompt hashes reproducibility ke liye kyun zaroori hain?**
*Answer:* Agar golden file edit ya silent model snapshot alias update ho jaaye toh pichhle week ka benchmark score aaj se compare nahi ho sakta — dataset checksums aur snapshot versions trace me pin karo. `[tags: evals, mlops]`
