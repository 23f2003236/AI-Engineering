---
title: Golden Datasets & RAG Metrics
description: Curating unanswerable and adversarial golden datasets and computing hit@k, MRR, nDCG, and refusal accuracy in Python.
tags: [evals, rag, testing]
status: evergreen
difficulty: intermediate
colab: notebooks/09_hybrid_rag_lab.ipynb
---

# 🎯 Golden Datasets & Exact Evaluation Metrics

## 1. Problem Pehle
Agar golden dataset me sirf 10 easy questions hon to model har baar 100% pass dikhayega aur production me fail hoga. Ek real golden set me 4 categories honi chahiye:
1. **Direct factual queries** (`expected_sources` + `expected_terms`)
2. **Exact-ID / keyword queries** (BM25 check!)
3. **Paraphrase / synonym queries** (Dense vector check!)
4. **Unanswerable / out-of-scope queries** (`expect_refusal: true` — hallucination check!)

## 2. Hands-on Code (Verified Metrics from Project 04)

```python
import math

def mrr_at_k(expected: list[str], retrieved: list[str], k: int) -> float:
    for rank, src in enumerate(retrieved[:k], start=1):
        if src in expected:
            return 1.0 / rank
    return 0.0

def ndcg_at_k(expected: list[str], retrieved: list[str], k: int) -> float:
    exp = set(expected)
    dcg = sum(1.0 / math.log2(r + 1) for r, s in enumerate(retrieved[:k], 1) if s in exp)
    idcg = sum(1.0 / math.log2(r + 1) for r in range(1, min(k, len(exp)) + 1))
    return round(dcg / idcg, 4) if idcg else 0.0

if __name__ == "__main__":
    print("MRR@3 :", mrr_at_k(["gateway.md"], ["cost.md", "gateway.md", "oncall.md"], 3))
    print("nDCG@3:", ndcg_at_k(["gateway.md"], ["cost.md", "gateway.md", "oncall.md"], 3))
```

## 3. Interview Q&A

**Q1. Golden set me unanswerable questions (`expect_refusal: true`) include karna kyun zaroori hai?**
*Answer:* Agar retrieval threshold bahut loose ho to har out-of-scope query par bhi model hallucinate karega; refusal cases precision aur grounding guardrails ko verify karte hain.

## 4. Interactive Quiz

<div class="atlas-quiz" data-title="Golden Datasets Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Rank 2 par sahi document milne par Reciprocal Rank (RR) kitna hota hai?",
        "options": ["0.5 (1 / 2)", "2.0", "1.0"],
        "answer": 0,
        "explain": "Reciprocal rank = 1 / rank_of_first_relevant_doc."
      }
    ]
  }
  </script>
</div>

**Related:** [RAG Evaluation](../rag/evaluation-production.md) · [Project 04](../projects/04-production-rag.md)
