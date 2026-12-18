---
title: Project 04 — Production-Ready Hybrid RAG
tags: [projects, rag, evals]
status: evergreen
difficulty: advanced
---

# 🛠️ Project 04 Walkthrough — Production Hybrid RAG + Eval Harness

**Folder:** `projects/04-production-rag/` · **Tests:** `8 passed`

## Architecture & File Tour

```mermaid
flowchart LR
    Docs["Sync Snapshot"] --> Store[("SQLiteStore")]
    Docs -->|"invalidate"| Cache["AnswerCache (LRU+TTL)"]
    Q["Query"] --> Hyb["retrieval.py (BM25 + Dense -> RRF k=60)"]
    Hyb --> Rerank["LexicalReranker + MMR"]
    Rerank --> Gate{"min_relevance >= 0.35?"}
    Gate -->|"Yes"| LLM["Grounded Answer"]
    Gate -->|"No"| Ref["Safe Refusal"]
```

- `src/prod_rag/bm25.py` — pure-Python Okapi BM25 inverted index.
- `src/prod_rag/retrieval.py` — RRF fusion (`k=60`), lexical reranker, MMR diversity selection (`lambda=0.7`).
- `src/prod_rag/eval.py` — offline golden-set evaluation (`hit@k`, `MRR`, `nDCG`, `term_coverage`, `refusal_accuracy`).

## Copyable Resume Bullet
- *Implemented a hybrid RAG engine combining Okapi BM25 and dense retrieval via Reciprocal Rank Fusion (`k=60`), MMR diversity selection, thread-safe TTL/LRU caching with write invalidation, and an automated golden-set evaluation harness (`hit@4`, `MRR`, `nDCG`, refusal accuracy).*

## Interview Q&A
**Q1. Project 04 me `min_relevance=0.35` calibrate kyun kiya gaya?**
*Answer:* Golden set verification ne dikhaya ki unanswerable queries accidental 1-word overlap par `0.25` score la rahi thi; threshold `0.35` par shift karne se `refusal_accuracy` `0.5` se `1.0` ho gayi bina valid hits miss kiye.

**Related:** [Projects Catalog](index.md) · [Advanced Retrieval](../rag/advanced-retrieval.md) · [Evals Driven Dev](../production-ai/evals-driven-development.md)
