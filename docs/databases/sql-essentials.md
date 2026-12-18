---
title: SQL Essentials
---

# SQL Essentials — SELECT se Window Functions tak

## 1. Introduction

SQL AI Engineer ki daily tool hai: conversation history dekhna, document ingestion status
check karna, token costs aggregate karna, eval results analyse karna. Yeh chapter SQL ka
practical core cover karta hai — har concept ek AI-app scenario ke saath, aur pura code
SQLite (zero setup) pe chal sakega.

## 2. Why does this exist?

LLM apps me jo data generate hota hai (messages, chunks, costs, eval runs) uski saare
questions SQL se answer hote hain. "Pichle hafte sabse mehenga model kaun tha?" = ek GROUP
BY query. Interface nahi hai, naya dashboard nahi banana — sirf query likho.

## 3. Learning objectives

- SELECT/WHERE/ORDER/GROUP BY/HAVING/DISTINCT/LIMIT
- JOINs (INNER/LEFT/RIGHT/FULL/self) ka working model
- Subqueries, CTEs, UNION
- Window functions, CASE, aggregates, views
- EXPLAIN se query optimisation

## 4. Prerequisites

[DBMS Fundamentals](dbms-fundamentals.md) — tables/keys/indexes ka model.

## 5. Conceptual explanation

### Reading order of a query

SQL likhne ka order aur **execution order** different hote hain — yeh samajhna half SQL hai:

```text
LIKHE:            EXECUTE HOTA HAI:
SELECT  cols      5. project
FROM    tables    1. from/join
WHERE   filter    2. row filter (BEFORE aggregation)
GROUP   by        3. group
HAVING  filter    4. group filter (AFTER aggregation)
ORDER   by        6. sort
LIMIT   n         7. slice
```

Isliye `WHERE` me aggregate function nahi likh sakte (`SUM(...)` ko filter karna ho to
`HAVING`).

### Base schema (poore chapter me yehi use hoga)

```sql
CREATE TABLE documents (
    id INTEGER PRIMARY KEY, title TEXT, status TEXT,      -- status: ready|failed|pending
    owner TEXT, created_at TEXT
);
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY, doc_id INTEGER REFERENCES documents(id),
    seq_no INTEGER, content TEXT, token_count INTEGER
);
CREATE TABLE usage_logs (
    id INTEGER PRIMARY KEY, model TEXT, op TEXT,          -- op: chat|embed|rerank
    prompt_tokens INTEGER, completion_tokens INTEGER,
    cost_usd REAL, created_at TEXT
);
```

### SELECT, WHERE, ORDER, LIMIT, DISTINCT

```sql
SELECT title, status, created_at
FROM documents
WHERE status = 'ready' AND created_at >= '2026-12-01'
ORDER BY created_at DESC
LIMIT 20;

SELECT DISTINCT owner FROM documents ORDER BY owner;   -- unique values
```

### Aggregate functions aur GROUP BY / HAVING

```sql
-- Har model ka cost breakdown
SELECT model,
       COUNT(*)                    AS calls,
       SUM(prompt_tokens)          AS prompt_tokens,
       SUM(completion_tokens)      AS completion_tokens,
       ROUND(SUM(cost_usd), 4)     AS total_cost
FROM usage_logs
WHERE created_at >= '2026-12-01'
GROUP BY model
HAVING SUM(cost_usd) > 1.0          -- group-level filter
ORDER BY total_cost DESC;
```

**AI Engineering scenario:** yeh query tumhara cost dashboard hai —
[production chapter](../production-ai/reliability-observability.md) me token tracking isi
type ke logs se aati hai.

### JOINs — do tables ka shaadi

```text
INNER JOIN:  dono me match → rows (common)
LEFT  JOIN:  left table sab + right match (right missing → NULL)
RIGHT JOIN:  mirror of left
FULL  JOIN:  dono sides sab (SQLite me nahi — UNION of LEFT+LEFT-EXCLUDING hack)
```

```sql
-- Ready documents + chunk counts (INNER)
SELECT d.title, COUNT(c.id) AS chunk_count, SUM(c.token_count) AS total_tokens
FROM documents d
JOIN chunks c ON c.doc_id = d.id
WHERE d.status = 'ready'
GROUP BY d.id, d.title
ORDER BY total_tokens DESC;

-- FAILED documents bhi dikhane hain (0 chunks included) → LEFT JOIN
SELECT d.title, COUNT(c.id) AS chunk_count
FROM documents d
LEFT JOIN chunks c ON c.doc_id = d.id
GROUP BY d.id, d.title;
```

**Self JOIN** — same table ko doosre alias se join (hierarchical data: replies, categories):

```sql
SELECT m.id AS msg, r.id AS reply
FROM messages m
LEFT JOIN messages r ON r.parent_id = m.id;
```

### Subqueries aur CTEs

```sql
-- Subquery: average se zyada cost wale calls
SELECT * FROM usage_logs
WHERE cost_usd > (SELECT AVG(cost_usd) FROM usage_logs);

-- CTE: readable multi-step analysis (modern standard)
WITH daily AS (
    SELECT DATE(created_at) AS day, SUM(cost_usd) AS spend
    FROM usage_logs GROUP BY DATE(created_at)
),
ranked AS (
    SELECT day, spend,
           ROW_NUMBER() OVER (ORDER BY spend DESC) AS rank
    FROM daily
)
SELECT * FROM ranked WHERE rank <= 7;   -- top-7 most expensive days
```

CTEs (>1 use ya complex logic) readability + composition dete hain. **UNION/UNION ALL:**
result sets vertical append — `UNION` dedupe karta hai (sort cost), `UNION ALL` fast.

### Window functions — row-by-row analytics

GROUP BY rows ko **collapse** karta hai; window functions **har row rakhte hue** aggregate
sath me dete hain:

```sql
-- Har document ke chunks ke andar running total + position share
SELECT doc_id, seq_no, token_count,
       SUM(token_count) OVER (PARTITION BY doc_id ORDER BY seq_no) AS running_tokens,
       ROUND(100.0 * token_count /
             SUM(token_count) OVER (PARTITION BY doc_id), 1) AS pct_of_doc
FROM chunks;

-- ROW_NUMBER / RANK / DENSE_RANK — top-N per group (classic interview!)
SELECT * FROM (
    SELECT model, cost_usd, created_at,
           ROW_NUMBER() OVER (PARTITION BY model ORDER BY cost_usd DESC) AS rn
    FROM usage_logs
) t WHERE rn <= 3;    -- har model ke top-3 most expensive calls
```

`ROW_NUMBER` (unique 1,2,3) vs `RANK` (ties share rank, gaps) vs `DENSE_RANK` (ties, no
gaps) — interview favourite difference.

### CASE, views

```sql
-- CASE = SQL ka if-else
SELECT model,
       CASE
         WHEN cost_usd > 0.10 THEN 'expensive'
         WHEN cost_usd > 0.01 THEN 'normal'
         ELSE 'cheap'
       END AS bucket,
       COUNT(*) AS calls
FROM usage_logs GROUP BY 1, 2;

-- VIEW = saved query (reusable logical table)
CREATE VIEW expensive_calls AS
SELECT * FROM usage_logs WHERE cost_usd > 0.10;
```

### EXPLAIN — optimisation checklist

```sql
EXPLAIN QUERY PLAN
SELECT c.* FROM chunks c JOIN documents d ON d.id = c.doc_id
WHERE d.status = 'ready' ORDER BY c.doc_id LIMIT 50;
```

Dekho: `SCAN` (full table scan — bade table par warning) vs `SEARCH ... USING INDEX`
(good). Fix order: (1) missing index banao filter/join columns par; (2) `SELECT *` narrow
karo; (3) `LIMIT` + pagination; (4) statistics (`ANALYZE`) fresh karo; (5) tab bhi slow →
query restructure (CTE materialise ya join order).

## 6. Internal working

SQLite/PostgreSQL dono planner-driven hain: query parse → plan tree (scan/join/sort
strategies cost estimates se) → execute. Joins: nested loop (chhote sets), hash join
(bade equi-joins), merge join (sorted inputs). Index use planner ki choice hai —
low-selectivity pe full scan faster ho sakta hai.

## 7. Visual explanation

```mermaid
flowchart LR
    T1["documents<br/>(8 rows)"] -->|JOIN on id| J["Join (nested loop/hash)"]
    T2["chunks<br/>(many rows)"] --> J
    J --> W["WHERE status='ready'"] --> G["GROUP BY doc"] --> H["HAVING"] --> O["ORDER BY"] --> L["LIMIT"]
```

**Diagram kya batata hai:** logical pipeline order — filter jaldi lagao (rows kam), join
keys indexed (fast lookups), aggregate end me.

## 8. Code demonstration — end-to-end runnable script

```python
# sql_demo.py — pura schema + sample data + 5 analysis queries
import sqlite3

conn = sqlite3.connect(":memory:")
conn.executescript("""
CREATE TABLE documents (id INTEGER PRIMARY KEY, title TEXT, status TEXT, owner TEXT, created_at TEXT);
CREATE TABLE chunks (id INTEGER PRIMARY KEY, doc_id INTEGER REFERENCES documents(id),
                     seq_no INTEGER, content TEXT, token_count INTEGER);
CREATE TABLE usage_logs (id INTEGER PRIMARY KEY, model TEXT, op TEXT,
                         prompt_tokens INTEGER, completion_tokens INTEGER,
                         cost_usd REAL, created_at TEXT);
INSERT INTO documents VALUES
 (1,'RAG Guide','ready','team-a','2026-12-01'),
 (2,'SQL Deep Dive','ready','team-a','2026-12-03'),
 (3,'Broken PDF','failed','team-b','2026-12-05');
INSERT INTO chunks VALUES
 (1,1,0,'intro',120),(2,1,1,'pipeline',180),(3,2,0,'joins',95),
 (4,2,1,'windows',140),(5,2,2,'ctes',110);
INSERT INTO usage_logs VALUES
 (1,'llama-3.1-8b','chat',900,120,0.002, '2026-12-10'),
 (2,'llama-3.1-70b','chat',900,300,0.021,'2026-12-10'),
 (3,'nv-embedqa','embed',1500,0,0.003,'2026-12-11'),
 (4,'llama-3.1-70b','chat',1200,450,0.031,'2026-12-12'),
 (5,'llama-3.1-8b','chat',600,80,0.0016,'2026-12-12');
""")

queries = {
    "cost by model": """
      SELECT model, COUNT(*) calls, ROUND(SUM(cost_usd),4) total
      FROM usage_logs GROUP BY model ORDER BY total DESC""",
    "docs with chunk counts (incl. failed)": """
      SELECT d.title, COUNT(c.id) chunks, COALESCE(SUM(c.token_count),0) tokens
      FROM documents d LEFT JOIN chunks c ON c.doc_id = d.id
      GROUP BY d.id ORDER BY tokens DESC""",
    "top call per model (window)": """
      SELECT model, cost_usd, created_at FROM (
        SELECT model, cost_usd, created_at,
               ROW_NUMBER() OVER (PARTITION BY model ORDER BY cost_usd DESC) rn
        FROM usage_logs) t WHERE rn = 1""",
    "running tokens per document (window)": """
      SELECT doc_id, seq_no, token_count,
             SUM(token_count) OVER (PARTITION BY doc_id ORDER BY seq_no) running
      FROM chunks""",
}
for name, sql in queries.items():
    print(f"\n=== {name} ===")
    for row in conn.execute(sql):
        print(row)
```

## 9. Line-by-line explanation

- `COALESCE(SUM(...), 0)` — LEFT JOIN me missing rows NULL aate hain; COALESCE default
  deta hai (failed doc ke liye 0 tokens).
- Window query me subquery zaroori hai — window function direct `WHERE` me filter nahi
  hota (execution order rule se); pehle compute, phir filter.
- `GROUP BY model ORDER BY total DESC` — alias `total` ORDER BY me allowed (SQLite/Postgres
  dono).

## 10. Execution aur 11. Expected output

```text
=== cost by model ===
('llama-3.1-70b', 2, 0.052)
('nv-embedqa', 1, 0.003)
('llama-3.1-8b', 2, 0.0036)

=== docs with chunk counts (incl. failed) ===
('SQL Deep Dive', 3, 345)
('RAG Guide', 2, 300)
('Broken PDF', 0, 0)

=== top call per model (window) ===
('llama-3.1-8b', 0.002, '2026-12-10')
('llama-3.1-70b', 0.031, '2026-12-12')
('nv-embedqa', 0.003, '2026-12-11')

=== running tokens per document (window) ===
(1, 0, 120, 120)
(1, 1, 180, 300)
(2, 0, 95, 95)
(2, 1, 140, 235)
(2, 2, 110, 345)
```

## 12. Practical application

- Usage dashboards, cost monitoring, ingestion QA (failed docs report).
- Eval analysis: per-category pass rates (`GROUP BY category, AVG(passed)`).
- Data cleanup migrations: UPDATE with JOIN patterns.

## 13. Common mistakes

- **GROUP BY me non-aggregated columns** — Postgres error, SQLite silently "first value"
  (dangerous!) — explicit `GROUP BY` all selected columns.
- **JOIN ke bina cross-product** — comma-separated FROM without WHERE = cartesian product.
- **LIMIT bina ORDER BY** — nondeterministic pagination.
- **`WHERE` vs `HAVING` confusion** — row-level vs group-level.
- **Functions on indexed columns** — `WHERE LOWER(email)=...` index bypass karta hai
  (use expression/partial indexes).

## 14. Performance aur security

- **Performance:** composite index (filter,sort) design; covering indexes; CTE materialise
  hints; batch inserts (`executemany`) vs row-by-row.
- **Security:** parameterised queries (`?`/`%s`) — string interpolation injection risk;
  views ke saath column-level access; audit logs sensitive tables pe.

## 15. Exercises

1. Har owner ka total token cost + average per call (2 decimals) nikalo.
2. Jo documents ke chunks 200+ tokens ke hain unki list (JOIN + WHERE).
3. Har document ka **sabse lamba chunk** window function se.
4. Daily spend CTE + 7-day moving average window se.
5. `EXPLAIN QUERY PLAN` pe exercise 2 ka plan analyze karo — index suggest karo.

**Answers (solutions):**

```sql
-- 1
SELECT owner, ROUND(SUM(u.cost_usd),4) spend, ROUND(AVG(u.cost_usd),4) avg_call
FROM usage_logs u JOIN documents d ON 1=0;  -- (usage owner nahi hai; docs se map karke)
-- Correct version: usage_logs me owner column add karke GROUP BY owner.
-- 2
SELECT d.title, c.content FROM documents d JOIN chunks c ON c.doc_id=d.id
WHERE c.token_count >= 200;
-- 3
SELECT doc_id, seq_no, token_count FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY doc_id ORDER BY token_count DESC) rn
  FROM chunks) t WHERE rn = 1;
-- 4
WITH daily AS (SELECT DATE(created_at) d, SUM(cost_usd) s
               FROM usage_logs GROUP BY 1)
SELECT d, s, ROUND(AVG(s) OVER (ORDER BY d ROWS BETWEEN 6 PRECEDING AND CURRENT ROW),4) ma7
FROM daily ORDER BY d;
```

Baaki [SQL Exercises chapter](sql-exercises.md) me detailed solutions hain.

## 16. Interview Questions

**Q1. WHERE vs HAVING?**
*Answer:* WHERE rows filter karta hai aggregation se pehle; HAVING groups filter karta
hai aggregation ke baad. Aggregate condition HAVING me. Performance rule: jo filter conditions aggregate function par depend nahi karti unhe hamesha `WHERE` me rakho taaki grouping se pehle hi rows kam ho jaayein.

**Q2. INNER vs LEFT JOIN aur kab LEFT chahiye?**
*Answer:* INNER = matches only; LEFT = sab left rows + matches (NULL fill). Jab missing
side bhi important ho — failed docs with 0 chunks. Warning: `LEFT JOIN` ke right table column par `WHERE right.col = ...` likhne se NULL rows drop hokar woh silently `INNER JOIN` ban jaata hai — condition `ON` me rakho.

**Q3. ROW_NUMBER vs RANK vs DENSE_RANK?**
*Answer:* ROW_NUMBER unique sequential; RANK ties same rank + gaps; DENSE_RANK ties same
rank no gaps. Top-N per group me ROW_NUMBER standard. Tie-handling analytics me agar two runners ka score equal ho aur dono top-3 tier me aane chahiye toh `DENSE_RANK` use karo warna `ROW_NUMBER` ek ko drop kar dega.

**Q4. Slow query ko optimize kaise karoge?**
*Answer:* EXPLAIN ANALYZE → bottleneck identify (scan/join/sort) → index on filter/join
cols → narrow columns → limit/pagination → stats refresh → restructure (CTE, join order).
Evidence-based, guess-based nahi.

**Q5. CTE vs subquery?**
*Answer:* CTE named + readable + reusable (multiple references), recursive queries
support; subquery inline compact. Modern planners dono ko similar treat karte hain
(Postgres 12+ CTE inline).

## 17. Quick Revision

- Execution order: FROM → WHERE → GROUP → HAVING → SELECT → ORDER → LIMIT.
- LEFT JOIN = "include unmatched left side"; COALESCE NULLs ko default.
- CTEs for multi-step; windows for per-row analytics (running totals, top-N per group).
- EXPLAIN QUERY PLAN = evidence, not vibes.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — SQL Essentials">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "SQL query execution order me WHERE aur HAVING me kya difference hai?",
        "options": ["WHERE rows ko GROUP BY se pehle filter karta hai; HAVING groups ko GROUP BY ke baad", "Dono exact same hain", "HAVING sirf DELETE me chalta hai"],
        "answer": 0,
        "explain": "Logical order: FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT."
      },
      {
        "q": "Har group ke andar top-N rows nikalne ke liye sabse clean SQL feature kaunsa hai?",
        "options": ["Window function (ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...))", "CROSS JOIN", "UNION ALL"],
        "answer": 0,
        "explain": "Window functions har row ke saath rank compute karti hain bina rows collapse kiye."
      }
    ]
  }
  </script>
</div>

- [SQL Exercises](sql-exercises.md) — practice set
- [DBMS Fundamentals](dbms-fundamentals.md) — theory layer
- [Vector Databases](vector-databases.md) — embedding storage + pgvector SQL

## 19. References

- SQLite docs — [sqlite.org/lang.html](https://www.sqlite.org/lang.html) (verified 2026-12-18)
- PostgreSQL SELECT — [postgresql.org/docs/current/sql-select.html](https://www.postgresql.org/docs/current/sql-select.html) (verified 2026-12-18)
- Window functions tutorial — [postgresql.org/docs/current/tutorial-window.html](https://www.postgresql.org/docs/current/tutorial-window.html) (verified 2026-12-18)
