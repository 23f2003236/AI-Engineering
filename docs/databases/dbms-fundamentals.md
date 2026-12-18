---
title: DBMS Fundamentals
---

# DBMS Fundamentals — Relational Model, ACID, Indexing aur Performance

## 1. Introduction

"Tumhare RAG app me document metadata kahan store hota hai?" — yeh sawaal hi tumhe DBMS me
le aata hai. SQLite se PostgreSQL tak, in-memory caches se vector stores tak — har storage
ka apna contract hai. Is chapter me relational databases ki core theory samajhte hain jo
40+ saal se production ka standard hai.

## 2. Why does this exist?

Bina DBMS ke data files me hota: concurrent writes corruption karte, half-complete
transactions reh jaate, queries slow aur ad-hoc hoti. DBMS ne yeh problems solve kiye:
**ACID transactions** (reliability), **indexes** (speed), **concurrency control** (parallel
users), **query engine** (declarative access). Yeh solved problems ko dobara solve karna
engineering ki waste hai — isliye databases use karte hain.

## 3. Learning objectives

- DBMS vs RDBMS, tables/rows/columns, keys (primary/foreign/candidate/composite)
- Normalisation (1NF–3NF/BCNF) + kab denormalise karna
- Relationships aur ER diagrams
- Transactions, ACID, isolation levels, deadlocks
- Indexing internals + performance + EXPLAIN
- Replication, partitioning, migrations

## 4. Prerequisites

[Part 01](../computer-science/index.md) basics + [Part 02](../python/index.md).

## 5. Conceptual explanation

### DBMS vs RDBMS

**DBMS** = data store + manage karne ka software (MongoDB, Redis bhi DBMS hain). **RDBMS**
= relational model par based DBMS (PostgreSQL, MySQL, SQLite): tables me structured data,
SQL access, ACID guarantees. Relational model ka superpower: **declarative queries** (tum
WHAT poochte ho, engine WHERE decide karta hai) + integrity constraints.

### Keys

| Key | Meaning | Example |
|---|---|---|
| Primary key | Row ki unique identity, NOT NULL | `documents.id` |
| Candidate key | Har possible unique identifier | `id`, `slug` |
| Composite key | Do+ columns ka combination unique | `(user_id, doc_id)` |
| Foreign key | Doosri table ka reference — relationships | `chunks.doc_id → documents.id` |

```sql
CREATE TABLE documents (
    id          BIGSERIAL PRIMARY KEY,
    title       TEXT NOT NULL,
    source_url  TEXT UNIQUE,           -- candidate key
    created_at  TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE chunks (
    id          BIGSERIAL PRIMARY KEY,
    doc_id      BIGINT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    seq_no      INT NOT NULL,
    content     TEXT NOT NULL,
    UNIQUE (doc_id, seq_no)            -- composite key
);
```

`ON DELETE CASCADE` = document delete ho to uske chunks bhi — orphan rows ka prevention.

### Normalisation — redundancy ki ilaaj

- **1NF:** har cell atomic (list values columns me nahi), rows unique.
- **2NF:** 1NF + non-key columns poore composite key par depend karein.
- **3NF:** non-key columns doosre non-key columns par depend na karein (transitive
  dependencies nahi).
- **BCNF:** har determinant candidate key ho.

Example: `documents(doc_id, title, author_name, author_email)` — author email title par
depend nahi karta, author par karta hai (3NF violation). Fix: alag `authors` table +
`author_id` reference. **Kab denormalise karein?** Read-heavy hot paths pe (join latency
chahiye) — e.g., chunk row me `doc_title` store karna. Tradeoff explicit hona chahiye:
write complexity + consistency risk vs read speed.

### Relationships aur ER diagram

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : creates
    CONVERSATIONS ||--|{ MESSAGES : contains
    CONVERSATIONS }o--o{ DOCUMENTS : "cited in"
    DOCUMENTS ||--|{ CHUNKS : split-into
    CHUNKS ||--o{ EMBEDDINGS : has

    USERS { bigint id PK  text email }
    DOCUMENTS { bigint id PK  text title  text status }
    CHUNKS { bigint id PK  bigint doc_id FK  text content }
```

**Diagram kya batata hai:** ek AI chat+RAG app ka data model. Cardinality notation:
`||--o{` = one-to-many, `}o--o{` = many-to-many (junction table ke through).

### Transactions aur ACID

- **Atomicity:** "sab ya kuch nahi" — transfer me debit+credit dono ya dono nahi.
- **Consistency:** constraints kabhi violate nahi (FK, unique, checks).
- **Isolation:** parallel transactions ek doosre ko corrupt na karein.
- **Durability:** committed data power-cut me bhi survive kare (WAL — write-ahead log).

AI example: RAG ingestion = document insert + N chunks insert + embeddings insert —
**ek transaction me**. Beech me fail hua to half-ingested document reh hi nahi jaana
chahiye (warna retrieval me garbage chunks).

### Isolation levels aur anomalies

| Level | Dirty read | Non-repeatable read | Phantom read |
|---|---|---|---|
| READ UNCOMMITTED | possible | possible | possible |
| READ COMMITTED (Postgres default) | blocked | possible | possible |
| REPEATABLE READ | blocked | blocked | possible* |
| SERIALIZABLE | blocked | blocked | blocked |

Higher isolation = more safety, less concurrency. Postgres me MVCC (multi-version
concurrency control) se readers writers ko block nahi karte.

**Deadlocks:** do transactions ek doosre ke locks ka wait karein. Prevention: locks ko
**consistent order** me acquire karo (e.g., hamesha id ascending), transactions chhote rakho.

### Indexing — speed ka engine

Index = data structure (PostgreSQL me default **B-tree**) jisse row lookup O(log n) par
aata hai (bina index: sequential scan O(n)).

```sql
CREATE INDEX idx_chunks_doc_id ON chunks (doc_id);          -- FK joins ke liye
CREATE INDEX idx_docs_status_created ON documents (status, created_at DESC);  -- composite
CREATE INDEX idx_chunks_content_trgm ON chunks USING gin (content gin_trgm_ops);  -- text search
```

Rules of thumb: (1) WHERE/JOIN/ORDER BY columns ko index karo — **actual query patterns
ke hisaab se**, sirf theoretically nahi; (2) composite index ka **order matters**
(leading column filter me use hona chahiye); (3) har extra index = write penalty; (4)
low-selectivity columns (status = 'active' 99% rows) pe index value kam.

### EXPLAIN — query planner ko sunna

```sql
EXPLAIN ANALYZE SELECT c.* FROM chunks c
JOIN documents d ON d.id = c.doc_id
WHERE d.status = 'ready' AND c.seq_no < 100
ORDER BY c.doc_id LIMIT 50;
```

Padhne ka tarika: **Seq Scan** bade table par = warning sign (index missing/worthless);
**Nested Loop** chhote sets pe achha, bade pe **Hash Join** better; `actual time` rows ke
numbers dekho; `Rows Removed by Filter` = scan kiya, discard kiya (wasted work). Row
estimate vs actual mismatch = stale statistics — `ANALYZE` chalao.

### Replication, partitioning, migrations

- **Replication:** primary + replicas — read scaling + high availability. Async replication
  = replication lag ka risk (replica par stale reads).
- **Partitioning:** badi tables ko logical pieces me (by range: `created_at` monthly; by
  hash: tenant_id) — queries/pruning fast, maintenance easy.
- **Migrations:** schema changes versioned scripts me (Alembic/SQLAlchemy,
  [FastAPI advanced](../fastapi/fastapi-advanced.md) me practical). Rules: additive changes
  pehle, destructive baad me, reversible migration likho, production me backup pehle.

## 6. Internal working

PostgreSQL process-per-connection architecture; WAL writes append-only (durability + fast);
B-tree pages disk blocks me 8KB; MVCC se transaction snapshot-based reads. Query planner
cost-based hai — statistics (`pg_stats`) par decisions.

## 7. Visual explanation

Upar ka ER diagram data model dikhata hai; indexing ka conceptual view:

```text
WITHOUT INDEX:  [row1][row2]...[row1000000]  → scan till found (O(n))
WITH B-TREE:         [root: 500k]
                  /            \
           [internal 250k]   [internal 750k]
              /    \            /     \
         [leaf..] [leaf..] [leaf..] [leaf..]   → ~20 page reads for 1M rows (O(log n))
```

## 8. Code demonstration — SQLite se end-to-end

```python
# dbms_demo.py — transactions + keys ka working demo (stdlib sqlite3)
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("PRAGMA foreign_keys = ON")
conn.executescript("""
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL UNIQUE
);
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY,
    doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    seq_no INTEGER NOT NULL,
    content TEXT NOT NULL,
    UNIQUE (doc_id, seq_no)
);
CREATE INDEX idx_chunks_doc ON chunks (doc_id);
""")

with conn:  # ek transaction — atomicity guarantee
    cur = conn.execute("INSERT INTO documents (title) VALUES (?)", ("RAG Guide",))
    doc_id = cur.lastrowid
    conn.executemany(
        "INSERT INTO chunks (doc_id, seq_no, content) VALUES (?, ?, ?)",
        [(doc_id, 0, "RAG = retrieval + generation"),
         (doc_id, 1, "Chunks feed the LLM context")],
    )

# Integrity check: duplicate (doc_id, seq_no) → IntegrityError
try:
    with conn:
        conn.execute(
            "INSERT INTO chunks (doc_id, seq_no, content) VALUES (?, ?, ?)",
            (doc_id, 1, "duplicate!"),
        )
except sqlite3.IntegrityError as e:
    print("Constraint caught:", e)

# Cascade delete verify
with conn:
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
print("chunks remaining after cascade:", conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
```

## 9. Line-by-line explanation

- `PRAGMA foreign_keys = ON` — SQLite me FK enforcement default off hota hai (gotcha!)
  — enable karna zaroori.
- `with conn:` — SQLite connection ka context manager = transaction; exception par
  **automatic rollback** (atomicity in action).
- `UNIQUE (doc_id, seq_no)` — composite constraint; same document me duplicate sequence
  impossible.
- Cascade test — delete document → chunks auto-gone; orphan prevention verified.

## 10. Execution aur 11. Expected output

```text
Constraint caught: UNIQUE constraint failed: chunks.doc_id, chunks.seq_no
chunks remaining after cascade: 0
```

## 12. Practical application

- **RAG metadata store:** documents + chunks + ingestion status tables (Capstone me).
- **Conversation history:** users/conversations/messages tables.
- **Rate limiting / cache:** Redis with TTL (different tool, same discipline).
- **Analytics:** usage, token costs, eval results — SQL me.

## 13. Common mistakes

- **N+1 queries** — loop me per-row query; JOIN ya `IN (...)` batch use karo.
- **SELECT \*** production code me — columns explicit; schema change pe safer.
- **Index har column par** — write penalty + planner confusion; query patterns follow karo.
- **Bade text columns ko unindexed bina limit** — pagination + full-text/vector indexes.
- **Migrations bina backup** — destructive migration = data loss risk.

## 14. Performance aur security

- **Performance:** connection pooling (SQLAlchemy pool), prepared statements, `LIMIT`
  always with pagination, statistics fresh rakho.
- **Security:** parameterised queries only (SQL injection se — string concat **kabhi
  nahi**), least-privilege DB users, encryption at rest + TLS, PII columns ko access
  control ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. SQLite in-memory pe `authors` + `books` (FK) schema banao — 1NF/3NF follow karke.
2. Cascade delete verify karo + rollback test (transaction me error throw karke).
3. Ek composite unique constraint design karo apne RAG schema me — justify karo.
4. 10k rows insert karke indexed vs unindexed lookup timing compare karo.

**Answers (verification):** 2 — rollback ke baad table unchanged. 3 — e.g.,
`UNIQUE(chunk_id, embedding_model)` — same chunk ke multiple model embeddings. 4 —
bade data par indexed lookup milliseconds me vs unindexed full scan measurable slower.

## 16. Interview Questions

**Q1. ACID explain karo example ke saath.**
*Answer:* Atomicity (all-or-nothing), Consistency (constraints maintained), Isolation
(concurrent transactions serialized logically), Durability (commit survives crash).
Example: RAG ingestion transaction — document+chunks+embeddings sab ya kuch nahi. Trade-off yeh hai ki strict `SERIALIZABLE` isolation contention aur locks badhata hai, isliye real systems aksar `READ COMMITTED` ya WAL mode + optimistic locking chunte hain.

**Q2. Primary key vs foreign key?**
*Answer:* PK = row identity within table (unique, not-null). FK = reference to another
table's key, referential integrity enforce karta hai (invalid references impossible). AI pipelines me foreign keys (`chunks.doc_id -> docs.id ON DELETE CASCADE`) orphan chunks roktein hain jabki bulk ETL load me index checks thode slower hote hain.

**Q3. Index kab use hota hai aur kab nahi?**
*Answer:* High-selectivity filters, joins, range queries, sort keys — index helps. Tiny
tables, low-selectivity columns, write-heavy hot paths (index maintenance cost) —
avoid. Planner actual stats dekh kar decide karta hai.

**Q4. Isolation levels aur phantom reads?**
*Answer:* Levels: RU/RC/RR/Serializable. Phantom = do same reads me naye rows appear
(koosna transaction insert). RR me snapshot se mostly blocked; Serializable strict —
Postgres MVCC implementations.

**Q5. N+1 problem?**
*Answer:* ORM loop me per-item queries; fix with JOIN/eager loading/batch IN queries.
Latency multiplier hota hai (n round-trips). Retrieval post-processing me jab top-20 chunk IDs ke parent docs loop me fetch kiye jaate hain tab yeh bug latency 20x badha deta hai.

## 17. Quick Revision

- RDBMS = tables + SQL + ACID; keys se integrity.
- 1NF→BCNF = redundancy control; denormalisation deliberate tradeoff.
- Transactions atomic; isolation levels tradeoff; deadlocks consistent-order se prevent.
- Indexes O(log n); EXPLAIN ANALYZE = evidence-based tuning.
- AI apps = multi-store: Postgres + Redis + vector DB.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — DBMS Fundamentals">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Database transactions me ACID ke 'A' (Atomicity) ka matlab kya hai?",
        "options": ["Ya to transaction ke saare operations commit honge, ya failure par poora rollback (all-or-nothing)", "Sab queries alphabetically run hongi", "Data sirf RAM me rahega"],
        "answer": 0,
        "explain": "Atomicity guarantees partial writes never leave the DB in an inconsistent half-done state."
      }
    ]
  }
  </script>
</div>

- [SQL Essentials](sql-essentials.md) — hands-on queries
- [Vector Databases](vector-databases.md) — embedding stores
- [FastAPI Advanced](../fastapi/fastapi-advanced.md) — SQLAlchemy integration

## 19. References

- PostgreSQL docs — [postgresql.org/docs](https://www.postgresql.org/docs/current/) (verified 2026-12-18)
- SQLite docs — [sqlite.org/docs.html](https://www.sqlite.org/docs.html) (verified 2026-12-18)
- Use The Index, Luke (indexing guide) — [use-the-index-luke.com](https://use-the-index-luke.com/) (verified 2026-12-18)
