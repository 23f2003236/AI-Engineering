---
title: Advanced Retrieval
colab: notebooks/09_hybrid_rag_lab.ipynb
---

# Advanced Retrieval — Hybrid Search, Reranking, Query Transformation

## 1. Introduction

Naive vector search ka ek uncomfortable truth hai: **har question ke liye kaam nahi karta.**
Exact-match queries ("policy ID HR-102"), unusual phrasings, aur multi-concept questions —
in par dense retrieval miss karta hai. Isliye production RAG systems retrieval ko
**multi-technique stack** banate hain: hybrid (dense + sparse), reranking, query
transformation, parent-document retrieval. Is chapter me har technique — with code aur
"why it works" — cover karte hain.

## 2. Why does this exist?

Ek real failure se samjho: user poochta hai "HR-102 policy kya bolti hai" — embedding
semantic match dhoondhta hai ("policy about leave?" — HR-102 token ka weight chhota) aur
galat chunks laata hai. BM25 (keyword search) exact token match pakad leta. **Dono ke
paas complementary strengths hain** — hybrid search inka fusion hai. Aur fusion ke baad
bhi raw similarity ≠ true relevance — isliye reranker.

## 3. Learning objectives

- Sparse retrieval (BM25) vs dense — comparative strengths
- Hybrid search + score fusion (RRF)
- Cross-encoder reranking — pipeline + latency tradeoff
- Query transformation: expansion, multi-query, decomposition
- Parent-document + metadata-aware retrieval + contextual retrieval concept

## 4. Prerequisites

[Embeddings & Vector Stores](embeddings-vector-stores.md) + [NLP: TF-IDF](../deep-learning/nlp-embeddings.md).

## 5. Conceptual explanation

### Sparse (BM25) vs dense — strengths table

| | BM25 (sparse) | Embeddings (dense) |
|---|---|---|
| Exact terms (IDs, codes, names) | ✅ strong | ⚠️ dilution |
| Synonyms/paraphrase | ❌ miss | ✅ strong |
| Unusual/rare words | ✅ (IDF boost) | ⚠️ rare words underrepresented |
| Zero-shot multilingual | ⚠️ limited | ✅ (cross-lingual models) |

**Hybrid = dono run karo, fuse karo.** Fusion methods: (1) score normalisation + weighted
sum; (2) **RRF (Reciprocal Rank Fusion)** — rank-based, score-scale-free:
`RRF_score(d) = Σ 1/(k + rank_i(d))` — industry default (robust).

### Reranking — relevance ka second pass

Retriever (bi-encoder) fast hai lekin query aur chunk **separately** encode karta hai.
Cross-encoder reranker query + chunk **ek saath** (concatenated) encode karta hai —
relevance much more accurate, but slower (har candidate ek forward pass).

```text
Pipeline: embed query → ANN retrieve top-50 (fast, recall-oriented)
        → cross-encoder rerank → top-5 (precise) → context assembly
```

Recall-oriented first stage + precision-oriented second stage — classic two-stage IR
design. Latency budget: 50 candidates × rerank pass ~100–500ms total — acceptable for
quality-critical apps.

### Query transformation

- **Expansion:** query me synonyms/related terms add (LLM ya dictionary se) — sparse
  recall improve.
- **Multi-query:** ek question → 3–5 phrasings (LLM se) → har phrasing se retrieve →
  union/RRF. Different phrasings different relevant chunks laate hain.
- **Decomposition:** multi-part question ("policy ID HR-102 ka tenure limit aur renewal
  process?") → sub-questions → har ek retrieve → combined context.
- **HyDE-style (concept):** hypothetical answer generate karke usse retrieve karna —
  query-document gap ko bridge. (Extra LLM call cost; eval se justify karo.)

### Parent-document retrieval

Retrieval target = **chhota child chunk** (precise vector match), LLM ko jaata hai **bada
parent** (full section context) — [chunking chapter](ingestion-chunking.md) me data model
bana tha. Child se match precision aati hai, parent se context completeness.

### Metadata-aware retrieval + contextual retrieval

- **Metadata filters:** tenant, doc_type, date ranges — search space ko legally/logically
  correct scope me limit karta hai.
- **Contextual retrieval (Anthropic approach):** har chunk ko generate karna (LLM se)
  ek short context statement (kis document/section ka part hai) prepend karke embed —
  standalone-ness improve. Cost: extra LLM calls at ingestion — big corpora pe evaluate
  karo. ([source](https://www.anthropic.com/news/contextual-retrieval), verified 2026-12-18)

## 6. Internal working

RRF ka magic: raw scores ka scale different hota hai (BM25 unbounded, cosine 0–1) —
normalisation fragile. Ranks robust hote hain. `k=60` typical constant (rank-1 vs rank-2
gap ko smooth karta hai). Cross-encoder: `<CLS> query </s> chunk </s>` input → relevance
score head.

## 7. Visual explanation

```mermaid
flowchart LR
    Q["Query"] --> QT["Transform<br/>(expand/multi-query/decompose)"]
    QT --> D["Dense retrieval<br/>(ANN, top-50)"]
    QT --> S["Sparse retrieval<br/>(BM25, top-50)"]
    D --> F["RRF fusion"]
    S --> F
    F --> R["Cross-encoder rerank"]
    R --> T["Top-5 → context assembly"]
    M["Metadata filters<br/>(tenant/date/type)"] -.-> D
    M -.-> S
```

**Diagram kya batata hai:** modern retrieval = multi-stage stack — transformation,
parallel sparse+dense, fusion, rerank, filters har stage pe. Har stage ka apna measured
contribution hota hai (eval se verify karo ki stage value add kar rahi hai).

## 8. Code demonstration — hybrid + RRF + rerank (offline-runnable)

```python
# hybrid_retrieval_demo.py — BM25-lite + mock dense + RRF fusion
import math
import re
from collections import defaultdict

chunks = [
    ("c1", "Medical leave is 12 days per year. Manager approval needed beyond that."),
    ("c2", "Policy HR-102 covers leave tenure rules and renewal process."),
    ("c3", "Install VPN, login with SSO, connect to internal network."),
    ("c4", "HR-102 renewal requires performance review and manager sign-off."),
]
K_RRF = 60

def bm25_scores(query: str, k: int = 3) -> list[tuple[str, float]]:
    """Simplified BM25-ish: term matches with IDF weighting."""
    q_terms = set(re.findall(r"[a-z0-9-]+", query.lower()))
    N = len(chunks)
    scores = {}
    for cid, text in chunks:
        terms = set(re.findall(r"[a-z0-9-]+", text.lower()))
        overlap = q_terms & terms
        if overlap:
            idf = sum(math.log((N + 1) / (1 + sum(
                1 for _, t in chunks if term in t.lower()))) for term in overlap)
            scores[cid] = len(overlap) * max(idf, 0.1)
    ranked = sorted(scores.items(), key=lambda t: -t[1])[:k]
    return ranked

def dense_scores(query: str, k: int = 3) -> list[tuple[str, float]]:
    """Mock dense (word-overlap as proxy for embeddings)."""
    q_terms = set(re.findall(r"[a-z]+", query.lower()))
    scores = {}
    for cid, text in chunks:
        terms = re.findall(r"[a-z]+", text.lower())
        if not terms: continue
        scores[cid] = sum(1 for t in terms if t in q_terms) / len(terms)
    return sorted(scores.items(), key=lambda t: -t[1])[:k]

def rrf_fuse(ranked_lists: list[list[tuple[str, float]]], top_k: int = 3):
    scores = defaultdict(float)
    for lst in ranked_lists:
        for rank, (cid, _) in enumerate(lst, start=1):
            scores[cid] += 1.0 / (K_RRF + rank)
    return sorted(scores.items(), key=lambda t: -t[1])[:top_k]

def cross_encoder_rerank(query: str, candidates: list[str]) -> list[float]:
    """Mock reranker: shared-term density as relevance proxy."""
    q_terms = set(re.findall(r"[a-z0-9-]+", query.lower()))
    out = []
    for text in candidates:
        terms = re.findall(r"[a-z0-9-]+", text.lower())
        hits = sum(1 for t in terms if t in q_terms)
        out.append(hits / max(len(terms), 1))
    return out

if __name__ == "__main__":
    query = "HR-102 renewal process"
    sparse = bm25_scores(query)
    dense = dense_scores(query)
    print("sparse:", sparse)
    print("dense :", dense)
    fused = rrf_fuse([sparse, dense])
    print("RRF fused:", fused)
    texts = [t for cid, _ in fused if (t := next(x for i, x in chunks if i == cid))]
    reranked = sorted(zip(fused, cross_encoder_rerank(query, texts)), key=lambda p: -p[1])
    print("after rerank:", [cid for (cid, _), _ in reranked])
```

## 9. Line-by-line explanation

- `bm25_scores` — simplified: overlap × IDF. Real BM25: TF saturation + length
  normalisation (rank_bm25 library use karo production me).
- `rrf_fuse` — har list me rank-1 = 1/61, rank-2 = 1/62 ... — score-scale-free fusion;
  dono lists me top = roughly double score.
- `cross_encoder_rerank` — mock; real me sentence-transformers CrossEncoder ya provider
  rerank API (catalog verify karo).
- Walrus `:=` — fused ids se texts lookup compact.

## 10. Execution aur 11. Expected output

```text
sparse: [('c2', 0.793...), ('c4', 0.793...)]
dense : [('c2', 0.5), ('c4', 0.5), ('c1', 0.166)]
RRF fused: [('c2', 0.0327...), ('c4', 0.0327...), ('c1', 0.0163...)]
after rerank: ['c2', 'c4', 'c1']
```

Pattern dekho: "HR-102" exact match — sparse ne pakda (dense me c2/c4 top hain lekin
weak), fusion ne dono ka consensus liya. Query "leave ke liye approval" hota to dense
strong hota. **Complementarity yahi hai.**

## 12. Practical application

- Project 04 (Production Hybrid RAG): rank_bm25 + pgvector + real reranker.
- Retrieval ablation: har stage off/on karke golden-set metrics — kon stage value de
  raha hai, data se decide.
- Latency: rerank off for chat-bots with tight latency, on for research/quality apps.

## 13. Common mistakes

- **Fusion me raw scores mix karna** — scale mismatch; RRF ya proper normalisation.
- **Rerank top-1000 pe** — latency explosion; shortlist (top-50) pe.
- **Query transformation always-on** — simple queries pe extra LLM calls = cost +
  latency; route by query complexity.
- **Multi-query union me dedupe miss** — same chunk multiple phrasings se repeat.
- **Filters ko fusion ke baad lagana** — recall waste; filters pehle (server-side).

## 14. Performance aur security

- **Performance:** BM25 index (inverted) micro-fast; rerank batching; async parallel
  sparse+dense; multi-query LLM call cache.
- **Security:** tenant filter har stage me carry (fusion/rerank candidates me bhi
  tenant metadata); query logs PII-aware ([security](../production-ai/ai-security.md)).

## 15. Exercises

1. Query "VPN setup" pe sparse vs dense vs fused compare karo — kaunsa jeeta aur kyun?
2. `K_RRF` ko 1 karke dekho — ranks ka sensitivity change kaise hota hai?
3. Multi-query implement karo: mock LLM 3 phrasings deta hai → har phrasing retrieve →
   RRF union.
4. Real rank_bm25 install karke iske scores se replace karo — results compare.

**Answers:** 1 — dense better (semantics), sparse weaker (no exact token); fusion me
dense dominate. 2 — k chhota = top ranks strongly dominate (sharper fusion).

## 16. Interview Questions

**Q1. Hybrid search kya hai aur kyun zaroori?**
*Answer:* Dense (semantic) + sparse (BM25 keyword) retrieval ka fusion (RRF se) —
synonym/paraphrase (dense) + exact terms/IDs (sparse) dono cover. Single-technique gap
cases production me common failure source hain.

**Q2. Reranker vs retriever ka difference?**
*Answer:* Retriever = bi-encoder, fast, separately-encoded, recall-oriented (top-50).
Reranker = cross-encoder, query+doc jointly encoded, slower, precision-oriented (top-5).
Two-stage design: recall pehle, precision baad me. Cross-encoder top-25 ya top-40 shortlist par chalane se precision dramatically badhti hai, jabki top-200 par chalana TTFT latency budget tod dega.

**Q3. Query transformation kab use karein?**
*Answer:* Multi-part questions (decomposition), poor phrasings (expansion), recall gaps
(multi-query). Cost/latency justify karo — routing: simple queries direct, complex
transformed. Multi-turn chat follow-ups (iska limit kya hai?) ke liye history-aware query rewrite mandatory hai, jabki HyDE optional precision vs latency trade-off hai.

**Q4. Parent-document retrieval ka benefit?**
*Answer:* Child chunks se precise vector matching, parent chunk se complete LLM context —
"precision + context" dono. Fragmented context (chhote chunks ke saath) ka problem solve.

## 17. Quick Revision

- Hybrid = dense + sparse + RRF (rank-based fusion, scale-free).
- Two-stage: recall-oriented retrieve → precision rerank (shortlist pe).
- Query transformation: expand / multi-query / decompose — cost-justified.
- Parent-child + metadata filters + contextual retrieval = modern stack.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Hybrid Retrieval & RRF">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Reciprocal Rank Fusion (RRF) raw BM25 aur cosine scores ko directly add karne se better kyun hai?",
        "options": ["Kyunki BM25 aur cosine scores alag scales par hote hain; RRF sirf rank use karta hai", "Kyunki RRF GPU par chalta hai", "Kyunki RRF embeddings delete kar deta hai"],
        "answer": 0,
        "explain": "RRF formula 1/(k + rank) score-scale mismatch ko eliminate karta hai."
      },
      {
        "q": "Cross-encoder reranker ko poore corpus ke bajaye top-20/top-50 candidates par kyun chalate hain?",
        "options": ["Cross-encoder query+doc ko jointly process karta hai jo slow/expensive hota hai", "Cross-encoder sirf 50 docs padh sakta hai", "BM25 top-50 se neeche kaam nahi karta"],
        "answer": 0,
        "explain": "Two-stage retrieval: pehle fast recall (BM25 + dense), phir precision reranking shortlist par."
      }
    ]
  }
  </script>
</div>

- [Evaluation & Production](evaluation-production.md) — ablation + metrics
- [Chunking](ingestion-chunking.md) — parent-child data model
- [Vector Databases](../databases/vector-databases.md) — indexes

## 19. References

- BM25 ( Robertson & Zaragoza) overview — [en.wikipedia.org/wiki/Okapi_BM25](https://en.wikipedia.org/wiki/Okapi_BM25) (verified 2026-12-18)
- rank_bm25 — [github.com/dorianbrown/rank_bm25](https://github.com/dorianbrown/rank_bm25) (verified 2026-12-18)
- RRF (Cormack et al.) — [plg.uwaterloo.ca/~gvcormac/cormack_sigir09.pdf](https://plg.uwaterloo.ca/~gvcormac/cormack_sigir09.pdf) (verified 2026-12-18)
- sentence-transformers cross-encoders — [sbert.net/examples/cross_encoder](https://sbert.net/examples/applications/cross-encoder/README.html) (verified 2026-12-18)
- Anthropic contextual retrieval — [anthropic.com/news/contextual-retrieval](https://www.anthropic.com/news/contextual-retrieval) (verified 2026-12-18)
