---
title: RAG Evaluation & Production
colab: notebooks/09_rag_evaluation.ipynb
---

# RAG Evaluation & Production Operations

## 1. Introduction

RAG system ka "kaam kar raha hai" bolna easy hai. Engineering question: **kitna acha,
kaunse questions fail, kya change se improve hua, aur production me kaise maintain
hoga?** Yeh chapter RAG ko measurable banata hai — retrieval/generation metrics, RAGAS-style
evaluation, incremental ingestion, monitoring, aur security — jo Project 04 aur Capstone
me implement hote hain.

## 2. Why does this exist?

Bina evaluation ke: chunking changes, model upgrades, prompt tweaks — sab "feel" par hote
hain aur regressions invisible rehte hain. Bina production operations ke: stale documents,
access leaks, latency/cost surprises. Eval + ops = RAG ka engineering maturity.

## 3. Learning objectives

- Retrieval metrics: precision@k, recall@k, MRR — implementation
- Generation metrics: faithfulness, answer relevance, citation accuracy
- RAGAS-style LLM-as-judge evaluation — design + limitations
- Golden dataset construction
- Production: incremental ingestion, access control, monitoring, cost, security

## 4. Prerequisites

[Advanced Retrieval](advanced-retrieval.md) + [ML metrics](../machine-learning/ml-foundations.md).

## 5. Conceptual explanation

### Golden dataset — evaluation ka foundation

30–100 cases, har case: `(question, expected_answer_hint, relevant_chunk_ids, metadata)`.
Sources: real user questions (best), SME-written cases, product FAQ. Edge cases include:
multi-doc questions, exact-ID queries, out-of-scope questions (refusal expected).

### Retrieval metrics

```text
Retrieved top-5: [c12, c3, c7, c9, c1]
Relevant (golden): {c3, c7, c15}

precision@5 = 2/5 = 0.40     (retrieved me kitne relevant)
recall@5     = 2/3 = 0.67    (relevant me kitne mile)
MRR          = 1/2 = 0.50    (pehla relevant result ka reciprocal rank)
```

- **recall@k** — primary north-star (relevant chunk mila ya nahi).
- **precision@k** — context pollution measure (irrelevant chunks LLM ko confuse karte hain).
- **MRR** — ranking quality (relevant result jitna upar, utna better).

### Generation metrics (RAGAS-style)

RAGAS framework ke core ideas — LLM-as-judge prompts se:

| Metric | Question | Judge prompt ka gist |
|---|---|---|
| **Faithfulness** | Answer context se supported hai? | "List claims in answer; check each against context" |
| **Answer relevance** | Answer question ka jawab hai? | "Generate questions from answer; similarity to original" |
| **Context relevance** | Retrieved context question se relevant? | "Rate relevance of each chunk" |
| **Citation accuracy** | Cited chunks actually support claims? | "Verify each citation maps to a claim" |

**Limitations (honest view):** LLM judges biased ho sakte hain (verbose answers ko
favour, self-consistency kam) — isliye: (1) sampled human review overlay; (2) metric
calibration (judge ko few rubric examples do); (3) regression **trends** > absolute
numbers.

### Offline vs online evaluation

- **Offline:** golden set run (CI me — [devops](../devops/docker-cicd.md)) — prompt/
  chunk/model changes gate.
- **Online:** production signals — user feedback (👍/👎), answer-level telemetry,
  query failure mining (refusals, follow-up "nahi mila" patterns) → naye golden cases.

### Production operations

**Incremental ingestion:** document update = new version ingest → verify (chunks count,
embed health) → atomic swap → old delete. Delete = tombstone + background vector purge.
**Access control:** tenant filters har retrieval call me; per-user document ACLs store
level pe enforce ([security chapter](../production-ai/ai-security.md)).
**Monitoring:** retrieval latency p95, zero-result rate, refusal rate, token cost/day,
faithfulness sample audit. **Cost:** caching repeat queries, chunk budget, smaller
embeddings where quality allows.

## 6. Internal working

LLM-as-judge implementation: rubric prompt + (question, context, answer) → JSON verdict
+ reasons. Judge model bhi API call hai — cost budget (eval runs sampling-based, full
runs critical changes par). Determinism: judge ko T=0; phir bhi judge variance ka awareness
rakho — multiple samples for critical gates.

## 7. Visual explanation

```mermaid
flowchart LR
    subgraph Offline
        G["Golden set<br/>(questions + relevant chunks)"] --> E["Eval runner"]
        E --> RM["Retrieval metrics<br/>recall@k, MRR"]
        E --> GM["Generation metrics<br/>faithfulness, relevance"]
    end
    subgraph Gate
        RM & GM --> CMP["Compare vs baseline<br/>regression gate"]
    end
    subgraph Online
        P["Production traffic"] --> FB["Feedback + telemetry"]
        FB --> G
    end
```

**Diagram kya batata hai:** eval loop — golden set offline metrics + regression gate +
production feedback jo dataset ko feed karta hai. Yeh continuous improvement ka engine hai.

## 8. Code demonstration — retrieval metrics + mini judge (mock)

```python
# rag_eval_demo.py — metrics from scratch + LLM-judge pattern (mocked)
def retrieval_metrics(retrieved: list[str], relevant: set[str], k: int = 5) -> dict:
    top = retrieved[:k]
    hits = [1 if c in relevant else 0 for c in top]
    precision = sum(hits) / k
    recall = sum(hits) / len(relevant) if relevant else 1.0
    mrr = 0.0
    for i, c in enumerate(top, start=1):
        if c in relevant:
            mrr = 1.0 / i
            break
    return {"precision@k": round(precision, 3), "recall@k": round(recall, 3),
            "mrr": round(mrr, 3), "hits": sum(hits)}

def judge_faithfulness(answer: str, context: str, judge) -> dict:
    """LLM-as-judge pattern: rubric + structured verdict (mock judge yahan)."""
    prompt = (
        "You verify groundedness. For each claim in the answer, decide if the "
        "context supports it. Return JSON: {\"supported\": [..], \"unsupported\": [..], \"score\": 0-1}\n"
        f"Context: {context}\nAnswer: {answer}"
    )
    verdict = judge(prompt)
    return verdict

def mock_judge(prompt: str) -> dict:
    return {"supported": ["12 days"], "unsupported": [], "score": 1.0}

if __name__ == "__main__":
    print(retrieval_metrics(
        retrieved=["c12", "c3", "c7", "c9", "c1"],
        relevant={"c3", "c7", "c15"}, k=5))
    print(judge_faithfulness(
        "Medical leave is 12 days per year.",  # context-supported claim
        "Medical leave is 12 days per year...", mock_judge))
```

## 9. Line-by-line explanation

- `precision` denominator `k` (retrieved size) vs `recall` denominator `len(relevant)`
  — dono alag questions poochte hain; dono track karo.
- `mrr` — first relevant hit ka position; early break (sirf first counts).
- Judge prompt me **structured JSON verdict + explicit rubric** — parse-able + auditable
  verdicts; score = supported/(total claims).

## 10. Execution aur 11. Expected output

```text
{'precision@k': 0.4, 'recall@k': 0.667, 'mrr': 0.5, 'hits': 2}
{'supported': ['12 days'], 'unsupported': [], 'score': 1.0}
```

(Metrics section ke worked example se exactly match — implementation verified.)

## 12. Practical application

- CI regression gate: golden set run on every prompt/chunk/model change
  ([devops](../devops/docker-cicd.md)).
- Project 04: eval suite with per-stage ablation reporting.
- Production dashboards: zero-result rate, refusal rate, p95 latency, cost/day.

## 13. Common mistakes

- **Sirf generation metrics, retrieval nahi** — root cause blind; retrieval pehle measure.
- **Golden set me overlap with training/index** — leakage; strict splits.
- **Judge ko blind trust** — human sample audit; verbose-bias calibration.
- **Absolute numbers par decisions** — judge variance; relative/trend comparisons.
- **Online signals ignore** — real failures golden set me nahi aate.

## 14. Performance aur security

- **Performance:** eval runs parallel (bounded concurrency); judge calls cached;
  sampling strategy (full set on release, sample on commit).
- **Security:** golden set sensitive data anonymise; eval results access-controlled;
  per-tenant metrics isolation ([security](../production-ai/ai-security.md)).

## 15. Exercises

1. 10-question mini golden set banao apne docs pe — retrieval metrics compute karo.
2. Faithfulness judge prompt improve karo (claim-listing rubric) aur ek hallucinated
   answer pe fail karna verify karo.
3. Ablation: hybrid off/on — recall@5 compare (mock data se bhi chalega).
4. Incremental ingestion simulation: document v2 add karo, stale chunks purge verify.

**Answers:** 2 — rubric me "each claim individually verified" step hallucination ko
unsupported bucket me daal deta hai; score drop = regression signal.

## 16. Interview Questions

**Q1. RAG quality kaise measure karte ho?**
*Answer:* Two layers: retrieval (precision@k, recall@k, MRR on golden set) + generation
(faithfulness, answer relevance, citation accuracy — RAGAS-style LLM-judge with human
audit). Regression gates in CI; production feedback loop.

**Q2. LLM-as-judge ke limitations?**
*Answer:* Bias (verbosity, position), variance, self-preference. Mitigations: rubric +
few-shot calibration, structured verdicts, sampled human review, trend-based decisions. Cost aur nondeterminism kam karne ke liye schema/citation checks deterministic code me rakho aur judge ko sirf semantic nuance slice par lagao.

**Q3. Document updates production me kaise?**
*Answer:* Versioned incremental ingestion — new version verify → atomic swap → old
purge; delete tombstones; status tracking; re-embed migration on model change. Content SHA-256 hash skip unchanged documents ko re-embed karne se bachata hai aur ingestion API cost ~80–95% tak reduce kar sakta hai.

**Q4. RAG system ki production monitoring ke key signals?**
*Answer:* Retrieval latency p95, zero-result rate, refusal rate, faithfulness sample
audit, token cost/day, stale-document age. Alerts on thresholds. Sudden refusal-rate spike usually broken ingestion/embedding mismatch dikhata hai, jabki gradual score decay corpus staleness signal karta hai.

## 17. Quick Revision

- Retrieval metrics pehle (recall@k north-star), generation metrics baad me.
- RAGAS-style judges: structured rubric + human audit + trends.
- Golden set = eval ka foundation; production feedback se grow karo.
- Ops: incremental versioned ingestion, tenant ACLs, latency/cost dashboards.

<div class="atlas-quiz" data-title="Quick Quiz — RAG Evaluation & Production">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "RAG evaluation me 'Faithfulness' metric kya check karti hai?",
      "options": [
        "User interface ka color contrast",
        "Kya generated answer sirf retrieved context par grounded hai bina unsupported claims fabricate kiye",
        "Embedding dimension size",
        "Database backup schedule"
      ],
      "answer": 1,
      "explain": "Faithfulness (groundedness) measure karta hai ki answer ke claims retrieved evidence se logically supported hain ya model ne hallucinate kiya."
    },
    {
      "q": "Multi-tenant production RAG system me cross-tenant data leak rokne ke liye access control kahan enforce hona chahiye?",
      "options": [
        "Sirf LLM system prompt me likh kar ('please dusre tenant ka data mat dikhana')",
        "Retrieval query layer par strict metadata/ACL filter ke saath context LLM tak pahunchne se pehle",
        "Client-side CSS me hide karke",
        "Response truncate karke"
      ],
      "answer": 1,
      "explain": "LLM prompts security boundary nahi hote; authorization filters retrieval query aur DB layer par enforce karna mandatory hai."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [Advanced Retrieval](advanced-retrieval.md) — ablation target
- [Reliability & Observability](../production-ai/reliability-observability.md)
- [AI System Designs](../system-design/ai-system-designs.md) — scalable RAG design

## 19. References

- RAGAS — [github.com/explodinggradients/ragas](https://github.com/explodinggradients/ragas) (verified 2026-12-18)
- Lewis et al. RAG — [arxiv.org/abs/2005.11401](https://arxiv.org/abs/2005.11401) (verified 2026-12-18)
- Anthropic contextual retrieval (eval patterns) — [anthropic.com/news/contextual-retrieval](https://www.anthropic.com/news/contextual-retrieval) (verified 2026-12-18)
