---
title: SQL Performance & EXPLAIN Plans
description: Composite index design, B-Tree vs GIN indexes, reading EXPLAIN ANALYZE plans, and fixing N+1 queries in AI backends.
tags: [databases, sql, performance]
status: evergreen
difficulty: intermediate
---

# ⚡ SQL Performance, Indexes & `EXPLAIN ANALYZE`

## 1. Problem Pehle
100 rows par har SQL query 1 ms leti hai; 10 million `llm_requests` rows par bina index ke ek dashboard query database lock kar deti hai. Guess karne ke bajaye **`EXPLAIN` plan** padh kar evidence-based optimize karna senior backend skill hai.

## 2. Core Concepts
- **B-Tree Index:** Equality (`=`), range (`>`, `BETWEEN`), `ORDER BY`, prefix `LIKE 'ord%'` ke liye default.
- **Composite Index Left-Prefix Rule:** `CREATE INDEX idx ON logs(tenant_id, created_at DESC)` tabhi fast chalta hai jab `WHERE` me `tenant_id` present ho; sirf `created_at` filter karne par index skip ho sakta hai!
- **GIN Index:** PostgreSQL me `JSONB` metadata aur full-text search (`tsvector`) ke liye.
- **N+1 Query Problem:** Loop ke andar per-user DB query chalane ke bajaye single `JOIN` ya `WHERE id IN (...)` use karo.

```mermaid
flowchart LR
    Q["SQL Query"] --> Plan["EXPLAIN QUERY PLAN / ANALYZE"]
    Plan -->|"Seq Scan (slow)"| Fix["Add Composite / Covering Index"]
    Plan -->|"Index Scan (fast)"| Done["Low p95 Latency"]
```

## 3. Hands-on Code (Runnable in SQLite)

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE logs (id INTEGER PRIMARY KEY, tenant TEXT, model TEXT, ts INT)")
conn.executemany("INSERT INTO logs (tenant, model, ts) VALUES (?, ?, ?)", [
    ("t1", "bolt", i) for i in range(500)
])
print("Before index:", conn.execute("EXPLAIN QUERY PLAN SELECT * FROM logs WHERE tenant='t1' AND ts > 400").fetchall())
conn.execute("CREATE INDEX idx_logs_tenant_ts ON logs(tenant, ts)")
print("After index :", conn.execute("EXPLAIN QUERY PLAN SELECT * FROM logs WHERE tenant='t1' AND ts > 400").fetchall())
```

## 4. Interview Q&A

**Q1. Composite index `(tenant_id, created_at)` me column order kyun matter karta hai?**
*Answer:* B-Tree left-to-right sorted hota hai. Equality filter (`tenant_id = ?`) pehle aur range/sort (`created_at > ?`) baad me rakhne se index range scan optimal hota hai.

**Q2. Covering index (`INCLUDE`) kya hota hai?**
*Answer:* Index ke leaf pages me query ke `SELECT` columns store hone se Postgres heap table read skip (**Index-Only Scan**) kar sakta hai. Trade-off yeh hai ki extra `INCLUDE` columns index size aur write amplification badhate hain, isliye sirf high-frequency read queries ke hot columns hi include karo.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="SQL Performance Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Query `WHERE tenant_id = 'a' AND created_at >= '2026-12-01' ORDER BY created_at DESC` ke liye best index order kaunsa hai?",
        "options": ["(tenant_id, created_at DESC)", "(created_at DESC, tenant_id)", "Sirf created_at"],
        "answer": 0,
        "explain": "Equality column (tenant_id) pehle aur range/order column (created_at) baad me rakhne se tight index scan milta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [SQL Essentials](sql-essentials.md) · [SQL Exercises](sql-exercises.md) · [DBMS Fundamentals](dbms-fundamentals.md)
