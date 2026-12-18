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
*Answer:* Agar retrieval threshold bahut loose ho to har out-of-scope query par bhi model hallucinate karega; refusal cases precision aur grounding guardrails ko verify karte hain. Balance track karne ke liye Answerable Recall aur Unanswerable Refusal Rate dono saath dekho, warna aggressive refusal valid user queries bhi block kar sakta hai.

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

## Flashcard Interview Q&As (Deep Review)

**Q2. Eval dataset minimum size aur stratification kaise decide karte hain naye AI feature launch par?**
*Answer:* Zero-to-one launch par 50–100 diverse cases (happy path, multi-hop, typos, unanswerable, prompt injection) se start karo aur 95% confidence interval narrow karne ke liye production error slices se 300+ tak grow karo. `[tags: evals, datasets]`

**Q3. `Hit@K`, `MRR`, aur `nDCG@K` ranking metrics me graded relevance (`0/1/2/3`) kab zaroori hota hai?**
*Answer:* Binary `hit@k` aur `MRR` check karte hain koi ek relevant doc mila ya nahi, par jab primary policy doc (score 3) reference footnote (score 1) se upar aana critical ho tab `nDCG` ranking quality precisely measure karta hai. `[tags: evals, metrics]`

**Q4. Exact-Match / String overlap (`BLEU`/`ROUGE`) open-ended RAG answers evaluate karne me fail kyun hote hain?**
*Answer:* Lexical metrics valid paraphrases ko zero score aur grammatically identical opposite negation ('use cache' vs 'never use cache') ko high overlap de sakte hain — semantic claims ya deterministic fact checklists use karo. `[tags: evals, metrics]`

**Q5. Retrieval recall fail vs Generation hallucination isolate karne ka exact debugging workflow kya hai?**
*Answer:* Pehle `context_recall` aur retrieved chunk inspection dekho: agar gold doc top-K me hi nahi hai toh LLM prompt tune karna waste hai (chunking/BM25 fix karo); doc present ho aur answer galat ho toh prompt/model fix karo. `[tags: evals, rag]`

**Q6. Eval set contamination (test questions accidentally RAG corpus ya fine-tune training me aana) kaise prevent karte hain?**
*Answer:* Held-out evaluation queries strict separate repo/store me versioned rakho, prompt examples me test queries mat copy karo, aur corpus ingest hashes par overlap check chalao. `[tags: evals, hygiene]`

**Q7. Bootstrap confidence intervals small 50-sample eval comparisons par false deployment decisions kaise rokte hain?**
*Answer:* 50 queries par `+4%` score difference random variance (`+-8%` CI) ke andar ho sakta hai; paired bootstrap / McNemar significance check dikhata hai kya delta actually real improvement hai. `[tags: evals, statistics]`

**Q8. A/B online metrics (`thumbs up`, retention) offline golden evals ko completely replace kyun nahi kar sakte?**
*Answer:* Online user clicks noisy, delayed, aur prompt-injection ya silent subtle factual errors ko catch nahi kar paate — users confident fluent wrong answers par bhi thumbs-up de dete hain, isliye curated offline evals ground truth anchor hain. `[tags: evals, product]`
