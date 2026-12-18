---
title: Hybrid RAG Calibration (BM25 + Dense RRF & MMR)
description: Engineering tradeoffs in calibrating k=60 Reciprocal Rank Fusion, cosine relevance thresholds, and MMR diversity in RAG pipelines.
date: 2026-12-16
tags:
  - garden
  - rag
  - engineering
---

# ⚖️ Note: Hybrid RAG Calibration (RRF `k=60`, Thresholds & MMR)

## Why Pure Vector Thresholds Fail on Synthetic or Sparse Corpora
Project 04 (`04-production-rag`) ki evaluation suite tune karte waqt dekha ki rigid `min_relevance=0.6` threshold real queries par valid paraphrases reject kar raha tha jab deterministic hashing ya small domain embeddings use kiye gaye. Calibrate karke `0.35` aur RRF fusion pairing lagane se false negatives khatam hue bina junk docs pass kiye.

## Reciprocal Rank Fusion vs Score Normalization
- **Naive Weighted Sum (`0.5 * bm25 + 0.5 * cosine`) bug:** BM25 unbounded hota hai (e.g., `0.0` to `25.0`), jabki cosine `[-1, 1]` me rehta hai. Ek single rare keyword match `bm25=18` dense semantics ko completely crush kar deta hai.
- **RRF (`1 / (k + rank)`):** Ranks par operate karta hai — units mismatch khatam! `k=60` standard parameter ensure karta hai ki rank 1 (`1/61 = 0.0164`) aur rank 2 (`1/62 = 0.0161`) ke beech steep cliff na bane, par jo chunk **dono** dense aur BM25 lists me top-5 me aaye wo clearly #1 win kare (`0.032+`).

## Runnable Calibration Script (RRF + Greedy MMR)

```python
def rrf_fuse(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    fused: dict[str, float] = {}
    for ranks in rankings:
        for pos, doc_id in enumerate(ranks, start=1):
            fused[doc_id] = fused.get(doc_id, 0.0) + 1.0 / (k + pos)
    return sorted(fused.items(), key=lambda x: x[1], reverse=True)

# Dense caught semantic match ("doc_leave"), BM25 caught exact ID ("doc_leave", "doc_sec9")
dense = ["doc_policy_summary", "doc_leave", "doc_onboarding"]
bm25 = ["doc_sec9", "doc_leave", "doc_holidays"]
winner = rrf_fuse([dense, bm25])
print("Fused ranking:", [(d, round(s, 5)) for d, s in winner[:3]])
assert winner[0][0] == "doc_leave"
```

## Production Takeaways
1. Always log **both** raw retrieval ranks (dense top-k, BM25 top-k) and post-rerank chunks so tum diagnose kar sako ki failure retrieval ka tha ya prompt generation ka.
2. **MMR (Maximal Marginal Relevance)** near-duplicate chunks (`lambda=0.7`) drop karke LLM context window ko diverse evidence deta hai.
3. **Golden Set Gate before Deploy:** Har baar jab chunk size, overlap, `k`, ya embedding model change karo, kam se kam 25-50 labeled query-to-doc pairs par `Recall@5`, `MRR`, aur `Faithfulness` compute karo. Agar keyword-heavy queries (`error code E-402`, `SKU-991`) par recall gir raha hai, to BM25 candidate depth badhao before touching prompts.
4. **Empty Index & Fallback:** Jab tenant ka knowledge base empty ho ya saare candidates similarity threshold ke neeche hon, LLM ko empty hallucination se bachane ke liye deterministic fallback answer return karo.

Read deep walkthrough: [Project 04 — Production Hybrid RAG](../../projects/04-production-rag.md) · [Contextual Retrieval & Reranking](../../rag/contextual-retrieval-and-reranking.md).
