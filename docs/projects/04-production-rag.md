---
title: Project 04 — Production-Ready Hybrid RAG
description: Deep walkthrough of prod_rag — Okapi BM25 + dense RRF (k=60), LexicalReranker, MMR diversity selection, thread-safe LRU+TTL AnswerCache with write invalidation, incremental sync, and offline golden eval harness.
tags: [projects, rag, evals]
status: evergreen
difficulty: advanced
colab: notebooks/09_hybrid_rag_lab.ipynb
---

# 🛠️ Project 04 Walkthrough — Production Hybrid RAG + Eval Harness

**Folder:** [`projects/04-production-rag/`](https://github.com/23f2003236/AI-Engineering/tree/main/projects/04-production-rag) · **Companion Notebook:** [Open in Colab](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/09_hybrid_rag_lab.ipynb) ([Source](https://github.com/23f2003236/AI-Engineering/blob/main/notebooks/09_hybrid_rag_lab.ipynb))

## 1. Problem & Business Value

Simple dense vector RAG production me chaar tarah se fail hota hai:
1. **Exact identifiers miss hona:** Error codes (`ERR-429`), queue names (`ingest-jobs`), aur SKUs semantic embeddings me blur ho jaate hain.
2. **Duplicate chunks filling top-k:** Same section ke 3 overlapping chunks saare context slots kha lete hain.
3. **Stale cached answers:** Document delete ya update hone ke baad bhi cache purana answer serve karta rehta hai.
4. **Blind prompt/threshold edits:** Golden evaluation suite na hone par `min_relevance` tweak karne se kab hallucination badh gaya pata nahi chalta.

Project 04 (`prod_rag`) ek production-grade **Hybrid RAG engine** build karta hai: pure-Python **Okapi BM25** + **Dense Vectors** combined via **Reciprocal Rank Fusion (`k=60`)** → **LexicalReranker** → **MMR (`lambda=0.7`)** → **Relevance Refusal Gate** → **LRU/TTL `AnswerCache`** (auto-invalidated on writes) + **Offline Golden Evaluation Harness** (`hit@k`, `MRR`, `nDCG`, `term_coverage`, `refusal_accuracy`).

## 2. Architecture Diagram

```mermaid
flowchart LR
    Docs["Sync Snapshot / Upload"] --> Ingest["parse + hash diff"]
    Ingest --> Store[("SQLiteStore\ndocs + chunks + revision")]
    Ingest -->|"invalidate()"| Cache["AnswerCache\nLRU + TTL"]
    Q["Query /v1/ask"] --> Cache
    Cache -->|"hit"| Resp["Cached Answer"]
    Cache -->|"miss"| Hyb["HybridRetriever\nBM25 + Dense -> RRF k=60"]
    Store --> Hyb
    Hyb --> Rerank["LexicalReranker + MMR"]
    Rerank -->|"top_relevance < min_relevance"| Refuse["Safe Refusal"]
    Rerank -->|"confident"| LLM["MockLLM / NvidiaChatLLM"]
    LLM --> Cache
    LLM --> Resp
    Golden["golden_set.json"] --> Eval["POST /v1/eval (use_cache=False)"]
```

## 3. Tech Choices & Why

| Decision | Choice Made | Why Not Alternatives? |
|---|---|---|
| **Rank Fusion** | Reciprocal Rank Fusion `1 / (rrf_k + rank)` (`rrf_k=60`) | BM25 scores `[0, ∞)` aur cosine `[-1, 1]` incompatible scales par hote hain; weighted sum weights corpus badalte hi toot jaate hain, jabki rank-based RRF zero calibration me robust hai. |
| **Diversity Selection** | MMR (`lambda=0.7`) | Top-k pure relevance me near-duplicate chunks repeat hote hain; MMR `λ*sim(q,d) - (1-λ)*max sim(d,selected)` diversity balance karta hai. |
| **Cache Invalidation** | Store revision + `cache.invalidate()` on every write/delete/sync | TTL expiry akeli stale deleted-doc citations nahi rok sakti; write-path invalidation instant consistency deta hai. |
| **Evaluation Bypass** | `run_evaluation()` calls `ask(..., use_cache=False)` | Eval agar cache hit return kare to retrieval/prompt regressions silently mask ho jayenge! |

## 4. Folder Tour

- [`pyproject.toml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/04-production-rag/pyproject.toml) — package config & `prod-rag` CLI script.
- `data/golden_set.json` & `sample_docs/` — curated eval suite (answerable + unanswerable refusal cases) and 6 engineering runbooks.
- `src/prod_rag/bm25.py` — pure-Python Okapi BM25 inverted index (`k1=1.5`, `b=0.75`).
- `src/prod_rag/retrieval.py` — `HybridRetriever`, `LexicalReranker`, and `mmr_select()`.
- `src/prod_rag/cache.py` — thread-safe `AnswerCache` (normalized SHA-256 keys, LRU eviction, monotonic TTL).
- `src/prod_rag/eval.py` — `hit_at_k`, `reciprocal_rank`, `ndcg_at_k`, `term_coverage`, `run_evaluation`.
- `src/prod_rag/pipeline.py` — `ProductionRAG` (`sync()`, `search()`, `ask()`, refusal gates).
- `src/prod_rag/api.py` — FastAPI service (`/v1/ingest`, `/v1/search`, `/v1/ask`, `/v1/eval`, `/v1/stats`).

## 5. Step-by-Step Build with Real Code

### Step 1: Pure-Python Okapi BM25 Index
Smoothed IDF `(N - df + 0.5)/(df + 0.5) + 1` positive rehta hai aur `k1=1.5, b=0.75` term saturation aur document length normalize karta hai:

```python
--8<-- "projects/04-production-rag/src/prod_rag/bm25.py:68:94"
```

### Step 2: Hybrid Search with RRF & MMR Diversity
`HybridRetriever.search()` dense vectors aur BM25 postings alag fetch karke `rrf_k=60` par merge karta hai. Phir `mmr_select()` greedy loop me redundant chunks penalize karta hai:

```python
--8<-- "projects/04-production-rag/src/prod_rag/retrieval.py:151:196"
```

```python
--8<-- "projects/04-production-rag/src/prod_rag/retrieval.py:262:296"
```

### Step 3: Thread-Safe LRU + TTL Answer Cache
`AnswerCache.make_key()` casing aur extra whitespace normalize karta hai aur `namespace` me embedder/LLM/`min_relevance` include karta hai taaki config change par cache collision na ho:

```python
--8<-- "projects/04-production-rag/src/prod_rag/cache.py:46:85"
```

### Step 4: Golden-Set Evaluation Metrics
`ndcg_at_k` logarithmic rank discount compute karke ideal DCG se normalize karta hai, aur `run_evaluation()` strictly `use_cache=False` pass karta hai:

```python
--8<-- "projects/04-production-rag/src/prod_rag/eval.py:80:99"
```

## 6. How to Run (Mock & Live Mode)

=== "Windows PowerShell (Mock + Live)"
    ```powershell
    cd projects\04-production-rag
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    $env:PYTHONPATH = "src"; $env:ATLAS_MOCK = "1"
    python -m prod_rag ingest sample_docs
    python -m prod_rag search "ingest-jobs queue" --mode hybrid --k 4
    python -m prod_rag ask "When does the gateway circuit breaker open?"
    python -m prod_rag eval
    uvicorn prod_rag.api:create_app --factory --port 8000

    # 2) Live NVIDIA NIM Mode
    $env:ATLAS_MOCK = "0"
    $env:NVIDIA_API_KEY = "nvapi-..."
    $env:NVIDIA_MODEL = "nvidia/nemotron-3.5-bolt-e4b"
    $env:NVIDIA_EMBED_MODEL = "nvidia/nemotron-3.5-embed-1b"
    python -m prod_rag eval
    ```

=== "Linux / Bash (Mock + Live)"
    ```bash
    cd projects/04-production-rag
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag ingest sample_docs
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag search "ingest-jobs queue" --mode hybrid --k 4
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag ask "When does the gateway circuit breaker open?"
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag eval
    PYTHONPATH=src ATLAS_MOCK=1 uvicorn prod_rag.api:create_app --factory --port 8000

    # 2) Live NVIDIA NIM Mode
    PYTHONPATH=src ATLAS_MOCK=0 NVIDIA_API_KEY="nvapi-..." \
      NVIDIA_MODEL="nvidia/nemotron-3.5-bolt-e4b" \
      NVIDIA_EMBED_MODEL="nvidia/nemotron-3.5-embed-1b" \
      python -m prod_rag eval
    ```

### Demo Screenshot / Recording Placeholder

```bash
asciinema rec p04-eval-demo.cast -c "python -m prod_rag ingest sample_docs && python -m prod_rag eval"
# Convert to GIF: agg p04-eval-demo.cast docs/assets/p04-demo.gif
```

## 7. Test Evidence

Actual `pytest` output on `projects/04-production-rag`:

```text
$ pytest -c projects/04-production-rag/pyproject.toml projects/04-production-rag/tests --cov=prod_rag -ra --no-header
..........s.................                                             [100%]
TOTAL                                                    1512     69    95%
Required test coverage of 80% reached. Total coverage: 95.44%
27 passed, 1 skipped in 2.02s
```

*(Note: 1 `@pytest.mark.live` smoke test skips unless `NVIDIA_API_KEY` is set; live hybrid ingest + grounded ask verified on NVIDIA NIM 2026-12-18.)*

Tests verify BM25 identifier preference, LRU+TTL cache expiry & write invalidation, incremental `sync()` add/update/skip/delete, hybrid+MMR+metadata filters, refusal gate, golden-set `hit@4` + `refusal_accuracy`, aur FastAPI endpoints.

## 8. Failure Modes & Defensive Handling

1. **Stale BM25 index after sync:** `HybridRetriever._ensure_bm25()` `self._bm25_revision != self.store.revision` check karke lazily rebuild karta hai.
2. **Low-relevance hallucination:** `ask()` top rerank score `< self.min_relevance` hone par LLM call hi nahi karta aur structured refusal return karta hai (`refused_reason="low_relevance"`).
3. **Post-delete stale cache:** `sync()` aur `delete_document()` cache invalidate karte hain taaki deleted docs kabhi cite na hon.
4. **Local `Annotated` alias 422 bug:** `from __future__ import annotations` ke saath `Pipe = Annotated[ProductionRAG, Depends(get_pipeline)]` module scope par rakha gaya hai (`create_app` ke andar rakhne par FastAPI `422` deta tha).

## 9. What Changes at 100x Scale

- **In-memory BM25 rebuild:** Har store revision change par poore corpus se Python BM25 index rebuild karna 10K chunks tak fast hai, par 5M chunks par infeasible — **PostgreSQL `GIN` `tsvector` + `pgvector` HNSW** ya OpenSearch par shift karo.
- **Process-local cache:** Multi-worker FastAPI pods me `AnswerCache` ko **Redis** me move karo keyed by `namespace + index_revision` taaki cross-worker invalidation instant ho.
- **Cross-Encoder Reranker:** `LexicalReranker` ko hosted neural cross-encoder (NVIDIA NeMo Retriever rerank / `bge-reranker`) se swap karo.

## 10. Cost & Latency Notes

- **Incremental `sync()` savings:** Snapshot me 95% unchanged files hon to `content_hash` check unn sab ko skip karta hai — embedding API cost aur time ~20× kam hota hai.
- **Cache hit latency:** Cached queries LLM generation (`~800–2000 ms`) aur retrieval skip karke `< 1 ms` me return hoti hain aur `0` LLM tokens kharch karti hain.
- **Rerank compute:** Lexical reranker `top_k=12` candidates par `< 0.3 ms` leta hai before sending only `top_k=4` chunks to LLM.

## 11. Interview Questions & Model Answers

**Q1. Hybrid Search me RRF raw BM25 + cosine score addition se better kyun hai?**
*Answer:* BM25 unbounded lexical scores (e.g. `4.2` ya `18.7`) deta hai jabki cosine `[-1, 1]` me hota hai. Dono ko directly add karne se ek retriever dominate kar leta hai. RRF sirf rank positions (`1 / (60 + rank)`) fuse karta hai isliye score distribution mismatch se immune rehta hai.

**Q2. Project 04 me `min_relevance` threshold tune karna kyun critical hai aur golden set kaise help karta hai?**
*Answer:* Agar threshold bahut low (e.g. `0.1`) ho to out-of-scope queries ek random stopword match par pass hokar hallucinate karengi; agar bahut high (`0.8`) ho to valid paraphrased queries refuse hongi. Golden set me unanswerable queries (`expect_refusal: true`) rakh kar precision/refusal tradeoff quantitatively calibrate hota hai.

**Q3. `AnswerCache` me `namespace` aur index write invalidation dono kyun zaroori hain?**
*Answer:* `namespace` model/embedder/threshold changes par stale cached answers serve hone se bachata hai; write invalidation (`ingest`, `sync`, `delete`) ensure karta hai ki deleted ya updated documents ke purane citations turant purge ho jayein.

**Q4. `nDCG@k` aur `MRR@k` ke beech kya difference hai?**
*Answer:* `MRR` sirf pehle sahi document ke rank (`1/r`) ko dekhta hai; `nDCG` top-k me multiple relevant documents aur unke logarithmic position decay (`1/log2(rank+1)`) ko ideal ordering ke against score karta hai.

**Q5. `from __future__ import annotations` ke saath FastAPI `Annotated` dependency bug kaise aata hai aur fix kya hai?**
*Answer:* PEP 563 annotations ko strings bana deta hai. Agar `Pipe = Annotated[..., Depends(...)]` function (`create_app`) ke local scope me define ho, to FastAPI runtime par string resolve karte waqt module globals me use nahi dhoondh paata aur `422` de deta hai. Fix: type aliases module scope par define karo.

## 12. Truthful Resume Bullets

- *Architected a Production Hybrid RAG engine (`prod_rag`) combining pure-Python Okapi BM25 and dense vector search via Reciprocal Rank Fusion (`k=60`), lexical reranking, and MMR (`lambda=0.7`) diversity selection.*
- *Implemented a thread-safe LRU/TTL `AnswerCache` with normalized SHA-256 keys and automatic write-path invalidation on incremental `sync()` and document deletions.*
- *Built an offline golden-set evaluation harness and FastAPI `/v1/eval` gate measuring `hit@k`, `MRR`, `nDCG`, `term_coverage`, and unanswerable `refusal_accuracy` with cache-bypass guarantees.*

## 13. Common Mistakes

- Evaluation harness me `use_cache=True` chhod dena jisse stale cached results eval pass dikha dein.
- `mmr_lambda` ko `0.0` set kar dena (pure diversity -> irrelevant chunks pick ho jaate hain).
- `sync()` me deleted documents remove karke BM25 revision increment ya cache invalidate karna bhool jaana.

## 14. Exercises — Extend It Yourself

1. **Weighted RRF tuning:** `HybridRetriever` me `bm25_weight` aur `dense_weight` CLI flags expose karke golden set par `MRR@4` compare karo.
2. **Periodic cache sweep:** `AnswerCache` me `purge_expired()` method add karo jo background timer ya `stats()` par expired entries clean kare.
3. **CI threshold gate:** CLI `eval` command me `--min-hit-rate 0.85 --min-refusal 1.0` flags add karo jo threshold fail hone par non-zero exit code dein.

## 15. Interactive Quiz

<div class="atlas-quiz" data-title="Project 04 Hybrid RAG Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Reciprocal Rank Fusion (RRF) formula `1 / (k + rank)` me typically `k=60` kyun rakhte hain?",
        "options": ["Top-1 aur lower ranks ke beech smooth score decay aur scale-invariance ke liye", "SQLite 60 rows limit ke liye", "Vectors ko 60 dims me compress karne ke liye"],
        "answer": 0,
        "explain": "k=60 top ranks ko over-dominance se bachata hai aur dual-list consensus reward karta hai."
      },
      {
        "q": "Golden evaluation run karte waqt `use_cache=False` pass karna kyun zaroori hai?",
        "options": ["Taaki actual retrieval aur generation regressions measure hon, stale cache hits nahi", "Cache SQLite lock karta hai", "Cache sirf mock mode me chalta hai"],
        "answer": 0,
        "explain": "Cached hits new prompt/retrieval changes ke bugs ko hide kar dete hain."
      }
    ]
  }
  </script>
</div>

**Related:** [Projects Catalog](index.md) · [Advanced Retrieval](../rag/advanced-retrieval.md) · [Evals-Driven Development](../production-ai/evals-driven-development.md)
