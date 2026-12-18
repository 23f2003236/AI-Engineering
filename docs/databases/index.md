---
title: Part 04 — Databases, DBMS & SQL
---

# Part 04 — Databases, DBMS & SQL

**Is part ka mission:** AI system ka data layer hi uski spine hai. Users, conversations,
documents, chunks, embeddings, evaluation results — sab kuch kisi database me rehta hai.
Interview rounds me SQL compulsory hai. Yeh part tumhe DBMS theory + practical SQL +
vector databases — teeno layers me solid banata hai.

## Is part ke chapters

| Chapter | Kya seekhoge | AI Engineering connection |
|---|---|---|
| [DBMS Fundamentals](dbms-fundamentals.md) | Relational model, keys, normalisation, ACID, transactions, indexing, replication | RAG app ki metadata store; embeddings ke saath ka data design |
| [SQL Essentials](sql-essentials.md) | SELECT se window functions tak, joins, CTEs, EXPLAIN | Daily queries + analytics + debugging |
| [SQL Exercises](sql-exercises.md) | 25+ exercises solutions ke saath (50+ target matrix me) | Interview SQL rounds ka practice |
| [Vector Databases](vector-databases.md) | Embeddings storage, ANN indexes, FAISS/Chroma/pgvector | RAG ka retrieval engine |

## Is part ke baad tumhe kya hona chahiye

1. Normalised schema design karna (1NF-3NF) aur kab denormalise karna hai — justify karna.
2. Joins, subqueries, CTEs, window functions likhna bina dekhe.
3. EXPLAIN output padh kar slow query ka root cause batana.
4. ACID aur isolation levels ko real scenarios se explain karna.
5. Vector database choose karna (FAISS vs pgvector vs Chroma) tradeoffs ke saath.

## Database selection framework (AI apps ke liye)

```mermaid
flowchart TD
    Q{"Data type kya hai?"} -->|"structured, relational"| RDB["PostgreSQL / SQLite"]
    Q -->|"high-speed cache / rate limits / sessions"| REDIS["Redis"]
    Q -->|"embeddings + similarity search"| VDB["pgvector / FAISS / Chroma"]
    Q -->|"raw files (PDFs, images)"| OBJ["Object storage (S3 / local FS)"]
    RDB & REDIS & VDB & OBJ --> COMB["Real AI apps usually:<br/>Postgres (metadata) + pgvector (vectors) + Redis (cache)"]
```

**Diagram kya batata hai:** ek "AI database" nahi hota — ek AI system me **multiple
purpose-built stores** hote hain. Capstone project ([Part 18](../projects/index.md)) me yehi
combination implement hoga.

**Shuru karo:** [DBMS Fundamentals →](dbms-fundamentals.md)
