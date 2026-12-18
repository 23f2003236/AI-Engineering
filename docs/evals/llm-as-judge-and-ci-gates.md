---
title: LLM-as-Judge & CI Regression Gates
description: Building calibrated pairwise/rubric judges, mitigating position and length bias, and wiring evals into GitHub Actions CI.
tags: [evals, devops, testing]
status: evergreen
difficulty: intermediate
colab: notebooks/22_llm_as_judge.ipynb
---

# ⚖️ LLM-as-Judge & Automated CI Regression Gates

## 1. Problem Pehle
Open-ended summaries aur faithfulness string equality se check nahi ho sakte. **LLM-as-Judge** ek structured rubric prompt use karta hai — par bina calibration aur bias control ke judge khud noisy hota hai!

## 2. Calibrated Rubric Design
- **Binary or 1–3 integer scale** better hai 1–100 se (high inter-rater consistency!).
- **Reference-grounded:** Judge ko question + retrieved context + candidate answer teeno do aur poochho: *"Is every claim in the answer supported by context?"*
- **CI Strategy:** Har PR par fast deterministic mocked evals (0s, $0); merge/nightly par live judge eval on golden subset!

```mermaid
flowchart LR
    PR["Pull Request"] --> Fast["CI Tier 1: Deterministic Pytest + Mocked Eval"]
    Fast -->|"Pass"| Nightly["CI Tier 2 (Scheduled/Manual): Live LLM Judge"]
    Nightly -->|"Score >= Threshold"| Report["Publish Eval Scorecard"]
```

## 3. Hands-on Code (Structured Faithfulness Judge Prompt)

```python
from pydantic import BaseModel, Field

class FaithfulnessVerdict(BaseModel):
    supported: bool
    unsupported_claims: list[str] = Field(default_factory=list)
    reason: str

def build_judge_prompt(context: str, answer: str) -> str:
    return (
        "Check if every factual claim in <answer> is directly supported by <context>.\n"
        "Return JSON matching {supported: bool, unsupported_claims: string[], reason: string}.\n"
        f"<context>{context}</context>\n<answer>{answer}</answer>"
    )

if __name__ == "__main__":
    v = FaithfulnessVerdict(supported=True, unsupported_claims=[], reason="All facts grounded in chunk 1.")
    print(v.model_dump_json())
```

## 4. Interview Q&A

**Q1. LLM-as-Judge par trust karne se pehle kya verify karte ho?**
*Answer:* Human-annotated 50–100 samples ke saath **human-judge agreement** (Cohen's kappa / accuracy) measure karte hain taaki judge rubric calibrated ho.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LLM Judge Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LLM Judge scoring ko consistent rakhne ke liye 1–100 ke bajaye kya prefer karna chahiye?",
        "options": ["Clear criteria ke saath Binary (Pass/Fail) ya 1–3 rubric scale", "Random float 0..100", "Single-word prompt 'Rate this'"],
        "answer": 0,
        "explain": "Coarse discrete rubrics with explicit definitions yield much higher consistency."
      }
    ]
  }
  </script>
</div>

**Related:** [Evals Driven Development](../production-ai/evals-driven-development.md) · [Golden Datasets](golden-datasets-and-metrics.md)
