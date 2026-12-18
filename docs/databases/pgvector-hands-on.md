---
title: pgvector Hands-On for Production RAG
description: Designing PostgreSQL + pgvector schemas, HNSW vs IVFFlat indexes, cosine operators, and tenant-filtered hybrid queries.
tags: [databases, rag, pgvector]
status: evergreen
difficulty: intermediate
---

# 🐘 pgvector Hands-On — SQL + Vector Search Ek Saath

## 1. Problem Pehle
Alag vector DB (e.g. separate Pinecone/Qdrant) + alag Postgres rakhne par **dual-write sync bugs** aate hain: document Postgres se delete hua par vector index me zinda raha! PostgreSQL + **`pgvector`** relational transactions, tenant metadata, BM25 (`tsvector`), aur HNSW vector search ek hi ACID database me deta hai.

## 2. Core Syntax & Index Choices
- Operators: `<->` (L2 distance), `<=>` (**Cosine distance** = `1 - cosine_similarity`), `<#>` (negative inner product).
- **HNSW vs IVFFlat:**
  - `HNSW`: better recall/speed tradeoff, build slower aur RAM zyada leta hai, incremental inserts easy (`vector_cosine_ops`).
  - `IVFFlat`: faster index build, par empty table par train nahi hota (`lists` tuning chahiye).

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE rag_chunks (
    chunk_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    source TEXT NOT NULL,
    content TEXT NOT NULL,
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', content)) STORED,
    embedding vector(1024) NOT NULL
);

CREATE INDEX idx_chunks_tenant ON rag_chunks(tenant_id);
CREATE INDEX idx_chunks_hnsw ON rag_chunks USING hnsw (embedding vector_cosine_ops)
  WITH (m = 16, ef_construction = 64);
CREATE INDEX idx_chunks_tsv ON rag_chunks USING gin (tsv);

-- Tenant-safe cosine top-5 query:
SELECT chunk_id, source, 1 - (embedding <=> $1::vector) AS cosine_sim
FROM rag_chunks
WHERE tenant_id = $2
ORDER BY embedding <=> $1::vector
LIMIT 5;
```

## 3. Production Gotcha: Selective Filter Recall Drop
Agar `tenant_id = 'small_org'` ke sirf 0.2% rows hain, to global HNSW index top-40 visit karne ke baad `WHERE tenant_id = ...` filter lagane par **0 results** return kar sakta hai! Fix: pgvector 0.8+ `hnsw.iterative_scan = relaxed_order`, ya large tenants ke liye **Postgres list partitioning by `tenant_id`**.

## 4. Interview Q&A

**Q1. `pgvector` me cosine similarity nikalne ka operator aur formula kya hai?**
*Answer:* `<=>` cosine distance deta hai (`0` = identical, `2` = opposite), isliye `1 - (embedding <=> $1)` cosine similarity hota hai aur `ORDER BY embedding <=> $1 ASC` top-k deta hai.

**Q2. Global HNSW + selective `WHERE tenant_id = ?` par recall kyun girta hai?**
*Answer:* HNSW pehle top `ef_search` global neighbors traverse karta hai, phir `WHERE` filter karta hai; agar target tenant ke chunks rare hain to candidates empty ho sakte hain. Fix: iterative scan ya tenant partitioning.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="pgvector Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "pgvector me `embedding <=> query_vec` kya return karta hai?",
        "options": ["Cosine distance (chhota = zyada similar)", "Exact cosine similarity (bada = better)", "BM25 keyword rank"],
        "answer": 0,
        "explain": "<=> cosine distance hai (1 - cosine_similarity), isliye ascending order me sort karte hain."
      }
    ]
  }
  </script>
</div>

**Related:** [Vector Databases](vector-databases.md) · [Advanced Retrieval](../rag/advanced-retrieval.md) · [AI System Designs III](../system-design/ai-system-designs-3.md)
