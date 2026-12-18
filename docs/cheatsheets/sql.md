---
title: SQL Cheatsheet
tags: [cheatsheet, sql, databases]
---
# 🗄️ SQL & Window Functions Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

**Logical Execution Order:** `FROM` → `JOIN` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `DISTINCT` → `ORDER BY` → `LIMIT`.

```sql
-- CTE + Window Function (Top-N per group)
WITH ranked AS (
  SELECT
    tenant_id,
    model,
    cost_usd,
    ROW_NUMBER() OVER (PARTITION BY tenant_id ORDER BY cost_usd DESC) AS rn,
    SUM(cost_usd) OVER (PARTITION BY tenant_id ORDER BY created_at) AS running_cost,
    LAG(cost_usd) OVER (PARTITION BY tenant_id ORDER BY created_at) AS prev_cost
  FROM llm_requests
  WHERE created_at >= CURRENT_DATE - INTERVAL '7 days'
)
SELECT tenant_id, model, cost_usd, running_cost
FROM ranked
WHERE rn <= 3;

-- Explain & Composite Index
EXPLAIN ANALYZE SELECT * FROM eval_runs WHERE model = 'bolt' AND category = 'rag' ORDER BY run_date DESC;
CREATE INDEX idx_eval_model_cat_date ON eval_runs (model, category, run_date DESC);
```

- `LEFT JOIN` + `WHERE right.id IS NULL` = unmatched left rows.
- `COALESCE(col, 0)` avoids `NULL` arithmetic poison.
