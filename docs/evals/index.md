---
title: Part 22 — LLM Evaluation & Testing
description: Golden datasets, deterministic retrieval & answer metrics, LLM-as-judge rubrics, CI regression gates, and online production monitoring.
tags: [evals, testing, rag]
---

# 🧪 Part 22 — LLM Evaluation & Testing

## Why This Part Matters
Traditional software me `assert fn(2) == 4` kaam karta hai, lekin LLM apps non-deterministic hain. Bina systematic evaluations ke ek chhota prompt edit ya chunk-size tweak production accuracy silently 18% gira sakta hai aur kisi ko pata bhi nahi chalta. **Evals** AI engineering ka true safety net aur senior-level differentiator hain — interviews me *"How did you measure your RAG/Agent didn't regress?"* sabse decisive question hota hai.

## Prerequisites & Time Estimate
- **Prerequisites:** [Part 02 — Pytest & Mocking](../python/testing-with-pytest-and-mocking.md), [Part 09 — RAG Evaluation & Production](../rag/evaluation-production.md).
- **Estimated Study Time:** 6–8 hours (metrics math + golden JSONL dataset + CI regression gate design).

## Complete Chapter Map

| Chapter | Kya Seekhoge | Core Skill |
|---|---|---|
| [Golden Datasets & Metrics](golden-datasets-and-metrics.md) | Stratified golden Q&A curation, `Recall@k`, `MRR`, `nDCG`, exact-match vs semantic grading | Quantitative retrieval + answer benchmarks |
| [LLM-as-Judge & CI Gates](llm-as-judge-and-ci-gates.md) | Pairwise vs rubric scoring, position/verbosity bias control, GitHub Actions eval gates | Automated PR regression protection |

## Projects & Related Chapters This Part Feeds
- [Project 04 — Production Hybrid RAG](../projects/04-production-rag.md) & [Project 08 — AI Capstone](../projects/08-ai-capstone.md): Offline `eval` runner jisme `Recall@k`, `MRR`, aur groundedness score threshold se neeche jaane par build fail hota hai.
- Deep companion: [Evals-Driven Development (Part 14)](../production-ai/evals-driven-development.md) · [Agent Evals (Part 13)](../agentic-ai/agent-evals.md).

## Common Mistakes Beginners Make
1. **Judge aur Generator same weak prompt me mix karna:** Clear rubric (1–5 anchored definitions) aur calibration human labels ke bina LLM judge sirf verbose answers ko favor karta hai!
2. **Sirf end-to-end answer grade karna:** Jab answer galat ho, alag **Retrieval Eval** (`Recall@k`) aur **Generation Eval** (`Faithfulness`) na hone se pata hi nahi chalta ki bug vector search me tha ya LLM prompt me.
3. **Golden dataset freeze na karna:** Production failures ko golden test set me add na karne se wahi edge cases baar-baar regress hote hain.

## 5-Question Self-Check
1. `Recall@5` aur `MRR` (Mean Reciprocal Rank) me kya difference hai aur kab dono track karne chahiye?
2. Pairwise LLM-as-a-Judge me position bias kaise detect aur eliminate kiya jaata hai?
3. Retrieval `Recall@5` high ho par `Faithfulness` low ho — iska root cause aur fix kya hoga?
4. CI pipeline me expensive live LLM evals vs fast deterministic offline evals kaise split karte hain?
5. Golden dataset build karte waqt unanswerable ("I don't know") queries include karna kyun zaroori hai?

**Shuru karo:** [Golden Datasets & Metrics →](golden-datasets-and-metrics.md)
