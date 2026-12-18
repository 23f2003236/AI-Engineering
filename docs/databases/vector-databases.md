---
title: Vector Databases
---

# Vector Databases — Embeddings Storage aur Similarity Search

## 1. Introduction

Classic database "WHERE email = 'x'" puchta hai — exact match. Vector database poochta hai:
**"is query ke semantically sabse paas wale 5 items kaun se hain?"** RAG ka retrieval engine
yahi hai. Is chapter me vector stores ka working model, index types, aur practical
technology selection (FAISS, Chroma, pgvector) seekhte hain.

## 2. Why does this exist?

10,000 chunks ke embeddings array me brute-force cosine search karna chhote scale pe chalta
hai, lekin 10M chunks pe per-query latency seconds me chali jaayegi. Vector databases ANN
(Approximate Nearest Neighbour) indexes, metadata filtering, CRUD aur persistence deta hai —
retrieval ko engineering-grade banata hai.

## 3. Learning objectives

- Vector index ka working model: brute-force vs ANN (HNSW, IVF)
- FAISS, Chroma, pgvector — kab kaun use karna
- Metadata filtering + hybrid search ka concept
- Similarity metrics (cosine vs inner product vs L2) ka storage-level meaning

## 4. Prerequisites

[Linear Algebra](../mathematics/linear-algebra-essentials.md) + [Embeddings](../deep-learning/nlp-embeddings.md).

## 5. Conceptual explanation

### Kaam kya hai — ek mental model

Vector DB = **(embedding, metadata, document) tuples ka store + similarity index + query
API**. Typical operations:

```text
add(id, embedding, metadata)        → insert
search(query_embedding, k, filter)  → top-k nearest ids + scores + metadata
update/delete(id)                   → CRUD (RAG ke document updates ke liye critical)
```

### Brute-force vs ANN

- **Brute-force (flat index):** har vector se compare — exact, O(n×d). Chhote datasets
  (<~100k) me bhi fast enough, aur **100% recall**.
- **HNSW (Hierarchical Navigable Small World):** graph-based ANN — layers me "highways";
  ~sub-linear search, high recall, memory-heavy (graph edges store karta hai).
- **IVF (Inverted File):** space ko clusters me todo, query sirf nearest clusters me
  search karo — faster, thoda recall loss (`nprobe` se tune).

Tradeoff triangle: **speed ↔ memory ↔ recall**. Ek improve = doosra sacrifice —
[system design chapter](../system-design/ai-system-designs.md) me isi ko design decision
banate hain.

### Metadata filtering — pure similarity se engineering tak

Real systems me sirf similarity kaafi nahi: "sirf is tenant ke documents", "sirf PDFs",
"last 6 months". Vector DBs metadata filters support karte hain:

```text
search(query_vec, k=5, filter={"tenant_id": "acme", "doc_type": "pdf"})
```

**Important:** pre-filtering (pehle filter, phir search) vs post-filtering (search, phir
filter) ka recall behaviour different hota hai — pre-filter generally correct for
tenant isolation.

### Metrics ka storage-level meaning

| Metric | Formula | Kab |
|---|---|---|
| Cosine similarity | dot / (‖a‖‖b‖) | General semantic search (default) |
| Inner product | a·b | Normalised embeddings (≈cosine) + recency/weight biases |
| L2 distance | ‖a−b‖ | Spatial models; pgvector default |

**Rule:** embeddings **normalised** hain (most embedding APIs normalise karte hain) to
inner-product index use karo — cosine ke equivalent aur compute cheap.

## 6. Technology selection — FAISS vs Chroma vs pgvector

| | FAISS | Chroma | pgvector |
|---|---|---|---|
| Type | Library (in-process) | Embedded DB | PostgreSQL extension |
| Best for | Research/batch, ultra-fast ANN | Prototyping, local RAG apps | Production + relational data |
| Persistence | Manual (files) | Built-in | Built-in (Postgres) |
| Metadata filtering | Manual | Yes | Yes (SQL!) |
| Ops overhead | Zero server | Low | Existing PG infra |

Decision framework:

- **Solo dev/prototype:** Chroma ya FAISS — minimal setup.
- **Production app already on PostgreSQL:** pgvector — ek hi DB me metadata + vectors +
  transactions + backups. Joins: "top chunks from docs where status='ready'" — SQL me.
- **Massive scale / GPU ANN:** FAISS ya dedicated vector DB (managed services).
- **Do not force every tool into one project** — use case hi technology choose karta hai.

## 7. Visual explanation

```mermaid
flowchart LR
    subgraph Ingest
      D["Document chunks"] --> E["Embedding model<br/>(d=768/1536)"]
      E --> V[("Vector store:<br/>id, vector, metadata")]
      M["Metadata: tenant,<br/>doc_id, seq, type"] --> V
    end
    subgraph Query
      Q["User question"] --> QE["Embed query"]
      QE --> S["ANN search<br/>top-k + filters"]
      V --> S
      S --> C["Context assembly<br/>→ LLM"]
    end
```

**Diagram kya batata hai:** vector store ingestion aur query dono paths ka hub hai —
embeddings + metadata saath me store hote hain, taaki search filtered + grounded ho.

## 8. Code demonstration — teeno ka minimal working example

```python
# vector_store_demo.py — FAISS-free, NumPy se core concept + pgvector SQL
import numpy as np

# ---- Concept demo: flat index (jaise FAISS IndexFlatIP ka working) ----
class FlatVectorIndex:
    """Normalised vectors + inner product = cosine similarity."""
    def __init__(self, dim: int):
        self.dim = dim
        self.ids: list[str] = []
        self.vectors: np.ndarray | None = None
        self.metadata: list[dict] = []

    def add(self, ids: list[str], vectors: np.ndarray, metadata: list[dict]):
        vectors = np.asarray(vectors, dtype=np.float32)
        vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)  # normalise!
        self.ids.extend(ids)
        self.metadata.extend(metadata)
        self.vectors = vectors if self.vectors is None else np.vstack([self.vectors, vectors])

    def search(self, query: np.ndarray, k: int = 3, filter_fn=None):
        q = query / np.linalg.norm(query)
        scores = self.vectors @ q                     # inner product ≡ cosine (normalised)
        order = np.argsort(scores)[::-1]
        results = []
        for idx in order:
            if len(results) >= k:
                break
            if filter_fn and not filter_fn(self.metadata[idx]):
                continue                              # pre-filtering style skip
            results.append({"id": self.ids[idx], "score": float(scores[idx]),
                            "meta": self.metadata[idx]})
        return results

if __name__ == "__main__":
    rng = np.random.default_rng(42)
    index = FlatVectorIndex(dim=4)
    index.add(
        ids=["c1", "c2", "c3"],
        vectors=rng.normal(size=(3, 4)),
        metadata=[{"tenant": "acme", "doc": "rag-guide"},
                  {"tenant": "acme", "doc": "sql-guide"},
                  {"tenant": "globex", "doc": "rag-guide"}],
    )
    hits = index.search(rng.normal(size=4), k=2,
                        filter_fn=lambda m: m["tenant"] == "acme")
    for h in hits:
        print(h)

# ---- pgvector SQL (production pattern; postgres server chahiye) ----
"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (
    id BIGSERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    tenant_id TEXT NOT NULL,
    embedding vector(768)
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);

-- Top-k with tenant filter (pre-filter + cosine similarity)
SELECT id, content, 1 - (embedding <=> $1::vector) AS similarity
FROM chunks
WHERE tenant_id = $2
ORDER BY embedding <=> $1::vector
LIMIT 5;
"""
print("pgvector SQL pattern upar comment me hai (server-based, verified syntax)")
```

## 9. Line-by-line explanation

- `vectors / norm(...)` — **storage-time normalisation**: phir inner product = cosine;
  query bhi normalise hota hai.
- `self.vectors @ q` — batch matmul saare scores ek saath (yahi FAISS flat index karta hai).
- `filter_fn` check **before** result append — pre-filtering semantics: sirf allowed
  candidates hi top-k ban sakte hain.
- pgvector: `<=>` operator = cosine **distance** (1 − similarity); HNSW index class
  `vector_cosine_ops` ko match karta hai (metric mismatch = wrong results, classic bug).

## 10. Execution aur 11. Expected output

```text
{'id': 'c1', 'score': 0.31..., 'meta': {'tenant': 'acme', 'doc': 'rag-guide'}}
{'id': 'c2', 'score': -0.08..., 'meta': {'tenant': 'acme', 'doc': 'sql-guide'}}
pgvector SQL pattern upar comment me hai (server-based, verified syntax)
```

(Random vectors — scores arbitrary; structurally: filtered top-2 sirf acme tenant se.)

## 12. Practical application

- **Project 03/04:** RAG engine Chroma/FAISS se shuru → production pgvector me migrate.
- **Multi-tenant SaaS:** tenant_id mandatory filter — isolation [security chapter](../production-ai/ai-security.md).
- **Document updates:** chunk re-embed karke upsert — stale embeddings ka cleanup schedule.

## 13. Common mistakes

- **Metric mismatch** — cosine-trained index pe L2 query ya vice-versa: silent wrong
  rankings. Ek metric choose karo aur index+query dono me match karo.
- **Query embeddings ko normalise na karna** jab storage normalised hai — scores biased.
- **Dimension mismatch** — embedding model badla to purane vectors invalid; migration
  re-embed zaroori.
- **Post-filtering ka recall loss** — filter after top-k pick = k kam ho jaata hai.
- **FAISS ko production DB samajhna** — library hai; persistence/CRUD tumhe manage karna.

## 14. Performance aur security

- **Performance:** HNSW `ef_search` tune (recall vs latency); batch upserts; vector
  quantisation (memory halve) tradeoff recall; hot query cache.
- **Security:** vectors + metadata dono PII ho sakte hain; tenant filter **server-side
  enforce** (client-supplied filter trust nahi); embeddings export ko bhi data-loss policy
  me include karo.

## 15. Exercises

1. `FlatVectorIndex` me `delete(id)` implement karo (vector row + id + metadata sync).
2. Filter k liye **post-filtering** banao aur pre-filter se results compare karo — kab
   differ karte hain?
3. 1M synthetic vectors (dim=64) se brute-force vs HNSW-ish sampling benchmark likho
   (FAISS install karke IndexFlatIP vs IndexHNSWFlat).
4. pgvector: local postgres + `CREATE EXTENSION vector` — schema banao aur ek insert +
   search query chalao.

**Answers:** 2 — post-filtering me top-k pool pehle cut hota hai: jab allowed candidates
sparse hain, pre/post results different (post kam items deta hai). 3 — flat = exact &
slower; HNSW = ~sub-ms & ≥95% recall typical settings pe. 4 — `<=>` vs `<->` (L2) operator
check karo.

## 16. Interview Questions

**Q1. ANN kya hai aur recall tradeoff kaise manage hota hai?**
*Answer:* Approximate Nearest Neighbour — sub-linear search (HNSW graph ya IVF clusters)
exactness sacrifice karke. Recall tune: HNSW ef_search/ef_construction, IVF nprobe;
benchmark golden-set pe recall measure karke settings choose karo.

**Q2. pgvector kyun production me popular hai?**
*Answer:* Ek database me relational data + vectors + transactions + backups + SQL
filtering — operational simplicity. "JOIN with chunks WHERE doc.status='ready' ORDER BY
embedding <=> q" — single query, single source of truth.

**Q3. Multi-tenant vector search kaise secure karte ho?**
*Answer:* Server-side mandatory tenant filter (pre-filter), row-level security policies,
per-tenant encryption keys option, aur eval me cross-tenant leakage test. Cache layer ko bhi tenant-prefixed key deni chahiye, warna Tenant B semantically similar query par Tenant A ke private answer chunks receive kar sakta hai.

**Q4. Embedding model change karna ho to migration kaise?**
*Answer:* Dual-write period (naya model bhi index me), shadow index build, eval me compare
(retrieval metrics), cutover + purane vectors ka re-embed background job. Dimension/schema
change = naya column/index, not in-place edit.

## 17. Quick Revision

- Vector DB = embeddings + metadata + ANN index + CRUD.
- Tradeoff triangle: speed ↔ memory ↔ recall; normalised vectors → IP = cosine.
- FAISS = library; Chroma = embedded DB; pgvector = production Postgres path.
- Pre-filter for tenant isolation; metric consistency = silent-correctness rule.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Vector Databases">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "HNSW index me `ef_search` badhane par kya tradeoff hota hai?",
        "options": ["Recall badhta hai, lekin query latency thodi badhti hai", "Storage disk double hoti hai", "Vectors delete ho jaate hain"],
        "answer": 0,
        "explain": "Higher ef_search explores more candidate neighbors in the graph, trading latency for higher recall."
      }
    ]
  }
  </script>
</div>

- [Embeddings & Vector Stores (RAG)](../rag/embeddings-vector-stores.md) — RAG context
- [Advanced Retrieval](../rag/advanced-retrieval.md) — hybrid + reranking
- [AI System Designs](../system-design/ai-system-designs.md) — scale decisions

## 19. References

- pgvector — [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector) (verified 2026-12-18)
- FAISS — [github.com/facebookresearch/faiss](https://github.com/facebookresearch/faiss) (verified 2026-12-18)
- Chroma docs — [docs.trychroma.com](https://docs.trychroma.com/) (verified 2026-12-18)
- HNSW paper (Malkov & Yashunin) — [arxiv.org/abs/1603.09320](https://arxiv.org/abs/1603.09320) (verified 2026-12-18)
