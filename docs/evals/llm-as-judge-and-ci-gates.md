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
*Answer:* Human-annotated 50–100 samples ke saath **human-judge agreement** (Cohen's kappa / accuracy) measure karte hain taaki judge rubric calibrated ho. Iske alawa pairwise swaps `(A,B)` + `(B,A)` run karke position bias aur length-preference bias eliminate karte hain before enabling CI merge gates.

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

## Flashcard Interview Q&As (Deep Review)

**Q2. Single-point Likert scoring (`1–5`) vs Pairwise (`A vs B`) LLM-as-judge kab kaunsa better signal deta hai?**
*Answer:* Pairwise comparisons absolute numeric calibration drift eliminate karke subtle prompt/model upgrades compare karne me zyada reliable hain, jabki anchored 1–5 rubrics regression tracking aur SLO threshold alerts ke liye natural hain. `[tags: evals, judge]`

**Q3. LLM judge prompt me binary Pass/Fail criteria 1–10 vague ratings se aksar better agreement kyun deta hai?**
*Answer:* Vague 'rate quality 1–10' run-to-run drift (`7` vs `8`) deta hai; clear atomic checklists ('Every factual claim has valid citation ID', 'Refused out-of-scope query') high human-judge agreement deti hain. `[tags: evals, judge]`

**Q4. Chain-of-Thought `'reasoning'` field verdict score se **pehle** JSON schema me rakhne se judge accuracy kyun badhti hai?**
*Answer:* Autoregressive generation me pehle token `score: 5` emit ho gaya toh model apna score justify karne lagta hai; pehle evidence-checking rationale likhwane se final score grounded aur consistent aata hai. `[tags: evals, prompting]`

**Q5. Position bias aur Verbosity bias judge results me detect aur neutralize kaise karte hain?**
*Answer:* Pairwise runs ko dono orders `(A, B)` aur `(B, A)` me run karke conflicting picks ko `TIE` mark karo, aur rubric me explicitly punish karo unnecessary repetition / filler words. `[tags: evals, judge]`

**Q6. CI merge gate par flaky probabilistic LLM judge builds developer productivity kaise slow karte hain aur fix kya hai?**
*Answer:* CI PR gates par deterministic assertions + temperature=0 rubric judge with 2–3% tolerance band rakho, aur borderline cases human review diff report me flag karo instead of random hard red builds. `[tags: evals, ci]`

**Q7. Self-enhancement bias ('GPT judges prefer GPT prose, Llama judges prefer Llama') kaise handle karte hain?**
*Answer:* Multi-judge calibration ya alag neutral judge model family (calibrated human rubric par Cohen's kappa verified) use karo jab across-model-family vendor comparisons run ho rahe hon. `[tags: evals, judge]`
