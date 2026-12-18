---
title: RAG Pipeline Cheatsheet
tags: [cheatsheet, rag]
---
# 🔍 RAG & Retrieval Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

| Stage | Best Default | Why |
|---|---|---|
| **Parsing & Chunking** | Recursive `500–800` chars, `100` overlap + metadata | Preserves boundaries + keeps context coherent |
| **Hybrid Retrieval** | Okapi BM25 + Dense Embeddings (`k=20` each) | BM25 catches exact IDs/error codes; Dense catches paraphrase |
| **Fusion (RRF)** | `sum(1 / (60 + rank))` | Merges BM25 & cosine scores without scale tuning |
| **Precision Filter** | Cross-Encoder Reranker + MMR (`lambda=0.7`) | High top-k relevance + low redundancy |
| **Safety & Grounding** | `min_relevance` refusal gate + `[1] [2]` citations | Stops hallucination when KB lacks the answer |
| **Evaluation** | `hit@k`, `MRR`, `nDCG`, `faithfulness`, `refusal_accuracy` | Separates retrieval failures from generation failures |

- **Critical Invariant:** Apply `tenant_id` / ACL metadata filters **before or inside** index search — never post-filter after `top_k` truncation!
- **Cache Invalidation:** Always invalidate answer cache on `ingest`, `sync`, or `delete`.
