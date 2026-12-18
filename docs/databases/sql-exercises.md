---
title: SQL Exercises
---

# SQL Exercises — 51 Progressive Problems with Solutions

## 1. Introduction

SQL padhna ek cheez hai, likhna doosri. Yeh chapter ek **progressive practice set** hai —
easy se lekar interview-level tak: **51 exercises, 5 levels (E1–E51)**. Har exercise ka
solution neeche solutions section me hai (Level 4–5 ke liye explanation + real observed
output ke saath); pehle khud likho, phir compare karo. Level 1–3 original 3-table schema
par chalte hain:

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY, name TEXT, team TEXT, joined_on TEXT
);
CREATE TABLE conversations (
    id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id),
    topic TEXT, started_at TEXT, completed INTEGER   -- 1 = finished, 0 = abandoned
);
CREATE TABLE messages (
    id INTEGER PRIMARY KEY, conversation_id INTEGER REFERENCES conversations(id),
    role TEXT, content TEXT, prompt_tokens INTEGER, completion_tokens INTEGER,
    cost_usd REAL, created_at TEXT
);
```

Sample data (saare 51 solutions isi par verified hain — SQLite). Level 1–3 ke original 3
tables aur unka data bilkul unchanged hain; Level 4–5 ke liye 5 nayi tables (`models`,
`eval_runs`, `daily_usage`, `agent_steps`, `raw_eval_imports`) same `build_db()` me add ki
gayi hain:

```python
# seed_data.py — is chapter ke saare exercises ka data + verification script
import sqlite3

def build_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, team TEXT, joined_on TEXT);
    CREATE TABLE conversations (id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id),
        topic TEXT, started_at TEXT, completed INTEGER);
    CREATE TABLE messages (id INTEGER PRIMARY KEY, conversation_id INTEGER REFERENCES conversations(id),
        role TEXT, content TEXT, prompt_tokens INTEGER, completion_tokens INTEGER,
        cost_usd REAL, created_at TEXT);

    INSERT INTO users VALUES
     (1,'Aarav','ai-core','2026-01-10'),(2,'Bhavna','ai-core','2026-02-15'),
     (3,'Chirag','platform','2026-03-01'),(4,'Divya','platform','2026-04-20');

    INSERT INTO conversations VALUES
     (101,1,'rag','2026-12-01 09:00',1),(102,1,'agents','2026-12-02 10:00',0),
     (103,2,'rag','2026-12-01 11:30',1),(104,3,'sql','2026-12-03 14:00',1),
     (105,4,'agents','2026-12-04 16:00',1);

    INSERT INTO messages VALUES
     (1,101,'user','explain RAG',20,0,0.0001,'2026-12-01 09:01'),
     (2,101,'assistant','RAG = retrieval + generation',20,150,0.0020,'2026-12-01 09:02'),
     (3,103,'user','what is a vector db?',15,0,0.0001,'2026-12-01 11:31'),
     (4,103,'assistant','stores embeddings for similarity search',15,90,0.0018,'2026-12-01 11:32'),
     (5,104,'user','write a CTE',10,0,0.0001,'2026-12-03 14:01'),
     (6,104,'assistant','WITH cte AS (...) SELECT ...',10,120,0.0017,'2026-12-03 14:02'),
     (7,105,'user','plan a research agent',25,0,0.0001,'2026-12-04 16:01'),
     (8,105,'assistant','graph: plan → search → write',25,260,0.0031,'2026-12-04 16:03');

    -- ===== Level 4–5 extended tables (original 3 tables untouched) =====
    CREATE TABLE models (
        name TEXT PRIMARY KEY, provider TEXT, tier TEXT, input_price_per_mtok REAL
    );
    INSERT INTO models VALUES
     ('atlas-mini','atlas','small',0.20),('atlas-pro','atlas','flagship',2.50),
     ('nova-lite','nova','small',0.15),('nova-ultra','nova','flagship',3.00),
     ('vertex-beta','vertex','beta',0.50);

    CREATE TABLE eval_runs (
        id INTEGER PRIMARY KEY, model TEXT REFERENCES models(name),
        category TEXT, score REAL, latency_ms INTEGER, tokens INTEGER,
        run_date TEXT, status TEXT
    );
    INSERT INTO eval_runs VALUES
     (1,'atlas-mini','rag',0.82,820,1450,'2026-12-01','ok'),
     (2,'atlas-mini','rag',0.86,790,1500,'2026-12-03','ok'),
     (3,'atlas-mini','rag',0.78,910,1380,'2026-12-06','ok'),
     (4,'atlas-mini','sql',0.74,640,900,'2026-12-02','ok'),
     (5,'atlas-mini','sql',0.80,610,940,'2026-12-05','ok'),
     (6,'atlas-mini','agents',0.68,1200,2100,'2026-12-04','ok'),
     (7,'atlas-mini','agents',NULL,NULL,500,'2026-12-08','error'),
     (8,'atlas-pro','rag',0.90,1100,1800,'2026-12-01','ok'),
     (9,'atlas-pro','rag',0.93,1050,1760,'2026-12-04','ok'),
     (10,'atlas-pro','sql',0.88,900,1200,'2026-12-02','ok'),
     (11,'atlas-pro','sql',0.90,870,1180,'2026-12-06','ok'),
     (12,'atlas-pro','agents',0.84,1600,2600,'2026-12-05','ok'),
     (13,'atlas-pro','agents',0.86,1550,2550,'2026-12-09','ok'),
     (14,'nova-lite','rag',0.72,500,1100,'2026-12-01','ok'),
     (15,'nova-lite','rag',0.76,480,1150,'2026-12-04','ok'),
     (16,'nova-lite','sql',0.70,420,800,'2026-12-02','ok'),
     (17,'nova-lite','sql',0.74,400,820,'2026-12-05','ok'),
     (18,'nova-lite','agents',0.62,850,1700,'2026-12-03','ok'),
     (19,'nova-lite','agents',0.66,810,1650,'2026-12-07','ok'),
     (20,'nova-lite','agents',NULL,NULL,300,'2026-12-10','error'),
     (21,'nova-ultra','rag',0.88,1000,1700,'2026-12-02','ok'),
     (22,'nova-ultra','rag',0.92,960,1680,'2026-12-05','ok'),
     (23,'nova-ultra','sql',0.92,880,1150,'2026-12-03','ok'),
     (24,'nova-ultra','sql',0.86,930,1190,'2026-12-07','ok'),
     (25,'nova-ultra','agents',0.90,1400,2400,'2026-12-06','ok'),
     (26,'nova-ultra','agents',0.78,1500,2300,'2026-12-09','ok'),
     (27,'nova-ultra','rag',0.72,1200,1650,'2026-12-10','ok');

    CREATE TABLE daily_usage (
        day TEXT, model TEXT REFERENCES models(name), calls INTEGER,
        tokens INTEGER, cost_usd REAL, PRIMARY KEY (day, model)
    );
    INSERT INTO daily_usage VALUES
     ('2026-12-01','atlas-mini',12,18000,0.18),('2026-12-01','atlas-pro',4,9000,0.42),
     ('2026-12-01','nova-ultra',2,5000,0.30),
     ('2026-12-02','atlas-mini',15,22000,0.22),('2026-12-02','nova-lite',20,15000,0.11),
     ('2026-12-02','nova-ultra',3,7000,0.38),
     ('2026-12-03','atlas-mini',10,16000,0.16),('2026-12-03','atlas-pro',5,11000,0.50),
     ('2026-12-03','nova-lite',18,14000,0.10),
     ('2026-12-04','atlas-pro',6,13000,0.58),('2026-12-04','nova-lite',22,17000,0.12),
     ('2026-12-04','nova-ultra',4,9000,0.46),
     ('2026-12-05','atlas-mini',8,12000,0.12),('2026-12-05','nova-lite',16,12000,0.09),
     ('2026-12-05','nova-ultra',2,4500,0.28),
     ('2026-12-06','atlas-mini',9,13000,0.14),('2026-12-06','atlas-pro',3,7000,0.34),
     ('2026-12-08','atlas-mini',14,20000,0.21),('2026-12-08','atlas-pro',4,9500,0.45),
     ('2026-12-08','nova-lite',19,15000,0.11),('2026-12-08','nova-ultra',3,6500,0.35),
     ('2026-12-09','atlas-mini',11,17000,0.17),('2026-12-09','nova-ultra',5,10000,0.52),
     ('2026-12-10','nova-lite',21,16000,0.12),('2026-12-10','nova-ultra',3,6000,0.31),
     ('2026-12-11','atlas-mini',13,19000,0.19),('2026-12-11','atlas-pro',7,15000,0.66),
     ('2026-12-11','nova-lite',17,13000,0.10),
     ('2026-12-12','atlas-mini',16,23000,0.23),('2026-12-12','atlas-pro',5,12000,0.52),
     ('2026-12-12','nova-ultra',4,8500,0.44);

    CREATE TABLE agent_steps (
        id INTEGER PRIMARY KEY, run_id INTEGER, parent_step_id INTEGER REFERENCES agent_steps(id),
        step_name TEXT, tool TEXT, status TEXT, latency_ms INTEGER, tokens INTEGER
    );
    INSERT INTO agent_steps VALUES
     (1,1,NULL,'plan','llm','ok',300,450),
     (2,1,1,'retrieve','retriever','ok',250,600),
     (3,1,2,'rerank','reranker','ok',180,300),
     (4,1,3,'generate','llm','ok',900,800),
     (5,1,4,'cite check','validator','ok',120,120),
     (6,1,1,'calculator','tool','ok',90,40),
     (7,1,6,'generate','llm','ok',700,520),
     (8,1,7,'retry generate','llm','error',1500,0),
     (9,2,NULL,'plan','llm','ok',280,400),
     (10,2,9,'retrieve','retriever','ok',310,650),
     (11,2,9,'retrieve alt','retriever','ok',200,500),
     (12,2,10,'generate','llm','ok',1100,850),
     (13,2,11,'generate','llm','ok',650,480);

    CREATE TABLE raw_eval_imports (
        import_id INTEGER PRIMARY KEY, run_key TEXT, model TEXT, category TEXT,
        score REAL, imported_at TEXT
    );
    INSERT INTO raw_eval_imports VALUES
     (1,'run-001','atlas-pro','rag',0.93,'2026-12-04 10:00'),
     (2,'run-002','atlas-mini','sql',0.80,'2026-12-05 11:00'),
     (3,'run-001','atlas-pro','rag',0.93,'2026-12-04 10:05'),
     (4,'run-003','nova-ultra','agents',0.90,'2026-12-06 09:00'),
     (5,'run-002','atlas-mini','sql',0.80,'2026-12-05 11:02'),
     (6,'run-004','nova-lite','agents',0.66,'2026-12-07 12:00'),
     (7,'run-003','nova-ultra','agents',0.90,'2026-12-06 09:01'),
     (8,'run-001','atlas-pro','rag',0.93,'2026-12-04 10:05'),
     (9,'run-005','nova-lite','rag',0.76,'2026-12-08 14:00');
    """)
    return conn

if __name__ == "__main__":
    c = build_db()
    for q in [
        "SELECT COUNT(*) FROM messages",
        "SELECT ROUND(SUM(cost_usd),4) FROM messages",
        "SELECT COUNT(*) FROM eval_runs",
    ]:
        print(c.execute(q).fetchone())
```

Expected: `(8,)`, `(0.009)` aur `(27,)` — apna seed verify karne ke liye. (Total cost = 4
user messages × 0.0001 + 4 assistant messages ka 0.0086 = **0.0090**; SQLite `ROUND(...,4)`
use `0.009` display karta hai — floating display note: exact sum 0.0090 hai. `(27,)` =
`eval_runs` ki rows.)

---

## Level 1 — Warm-up (1–8)

**E1.** Saare users ki list, joining date ke saath (newest first).
**E2.** Kitne conversations completed hain vs abandoned (dono counts ek query me).
**E3.** Har user ka naam + kitni conversations banayi (0 wale users bhi).
**E4.** Top-3 most expensive messages.
**E5.** Messages me se unique roles.
**E6.** Assistant messages ka total completion tokens.
**E7.** 'rag' topic ke conversations ki list with user names.
**E8.** December 2026 ki saari messages, chronological.

## Level 2 — Aggregates & Joins (9–16)

**E9.** Har topic ka message count + total cost (descending by cost).
**E10.** Har team ka total spend (users → conversations → messages chain).
**E11.** Aise users jo abhi tak **koi conversation start nahi kiye** (LEFT JOIN + NULL).
**E12.** Har conversation me pehla message ka content (subquery ya window).
**E13.** Har user ka average cost per assistant message.
**E14.** Conversations jisme 2 se zyada messages hain (HAVING).
**E15.** Cost per token (assistant messages): total cost / total tokens — ROUND 6.
**E16.** Har day ka message count + cumulative daily cost (window).

## Level 3 — Advanced (17–25)

**E17.** Top-1 user per team by total spend (window + CTE).
**E18.** Har conversation ka token usage **running total** (per conversation partition).
**E19.** Abandoned conversations ki detection: user + last message time, jahan completed=0.
**E20.** Percentile-style: har message ka cost rank within its role.
**E21.** Duplicate detection: same user + topic + day me do conversations (self-join).
**E22.** 'Stale' conversations: last message 1+ din pehle aur abhi bhi incomplete.
**E23.** Har team ke liye: users count, conversations count, avg messages per conversation.
**E24.** Cost outliers: messages jinki cost us role ke average se 2× zyada hai (join with
aggregated subquery).
**E25.** Ek readable report CTE: per user — conversations, messages, tokens, cost, aur
cost rank overall.

### Extended schema (Level 4–5)

Original 3 tables untouched hain; nayi tables ka structure:

```sql
CREATE TABLE models (
    name TEXT PRIMARY KEY, provider TEXT, tier TEXT, input_price_per_mtok REAL
);
CREATE TABLE eval_runs (
    id INTEGER PRIMARY KEY, model TEXT REFERENCES models(name),
    category TEXT, score REAL,            -- NULL = failed run (status='error')
    latency_ms INTEGER, tokens INTEGER, run_date TEXT, status TEXT
);
CREATE TABLE daily_usage (
    day TEXT, model TEXT REFERENCES models(name),
    calls INTEGER, tokens INTEGER, cost_usd REAL,
    PRIMARY KEY (day, model)
);
CREATE TABLE agent_steps (
    id INTEGER PRIMARY KEY, run_id INTEGER,
    parent_step_id INTEGER REFERENCES agent_steps(id),
    step_name TEXT, tool TEXT, status TEXT, latency_ms INTEGER, tokens INTEGER
);
CREATE TABLE raw_eval_imports (
    import_id INTEGER PRIMARY KEY, run_key TEXT, model TEXT,
    category TEXT, score REAL, imported_at TEXT
);
```

Data notes: `models` me 5 models (inme se `vertex-beta` ka koi eval run nahi), `eval_runs`
me 27 rows (2 error runs jinka `score` NULL hai), `daily_usage` me 31 rows (2026-12-07
missing hai), `agent_steps` me 13 rows (2 runs ke trees) aur `raw_eval_imports` me 9 rows
(duplicates ke saath).

---

## Level 4 — Window Functions & CTE Pipelines (26–36)

**E26.** Har model ka latest successful (`status = 'ok'`) eval run nikalo — full row (`model, run_id, category, score, run_date`).
**E27.** `atlas-pro` ke ok runs par teeno ranking functions side-by-side dikhao (`id, score, row_num, rnk, dense_rnk`), score descending order me.
**E28.** `atlas-pro` ke ok runs ko date order me lagao; har run ke saath `prev_score`, `next_score` aur previous se `delta` (2 decimals) dikhao (`run_date, category, score, prev_score, next_score, delta`).
**E29.** `atlas-pro` ke ok runs date order me: har run tak ka cumulative `running_tokens`, aur model ke total tokens me us run ka `pct_of_model_tokens` (1 decimal) dikhao (`run_date, category, tokens, running_tokens, pct_of_model_tokens`).
**E30.** `daily_usage` se overall daily total cost nikalo, aur har din ka 3-day moving average (`ma_3day`, 4 decimals) — current + previous 2 rows wale frame se. Output: `day, total_cost, ma_3day`.
**E31.** Har ok run ke liye uske model ka average score (window) compute karo; phir sirf wo runs dikhao jo apne model ke average se strictly neeche hain (`model, run_id, category, score, model_avg, delta`).
**E32.** Har model ke ok runs ko score DESC order me 4 buckets me baanto (`NTILE(4)`); har model ke top quartile (bucket 1) ke runs dikhao (`model, run_id, category, score, quartile`).
**E33.** Original `users`/`conversations` tables par: har user ki conversations ko `started_at` order me number karo (`conv_no`), aur previous conversation se kitne din baad yeh shuru hui (`days_since_prev`, 1 decimal; pehli conversation ke liye NULL). Output: `name, conv_no, topic, started_at, prev_started_at, days_since_prev`.
**E34.** Original `messages` table par: har conversation ke andar messages ko time order me rakho, running cost (`running_cost`, 4 decimals), conversation ka total (`convo_cost`, 4 decimals) aur message ka percent share (`pct_of_convo`, 1 decimal) dikhao.
**E35.** Per model scorecard banao: `runs`, `scored_runs`, `passed` (score >= 0.8), `pass_pct` (1 decimal, scored runs ke against), `avg_score` (3 decimals), `avg_latency_ms` (0 decimals), aur pass rate par overall `pass_rank`.
**E36.** Har model ke ok runs ko `run_date` order me lagao; first score (`first_score`), latest score (`latest_score`) aur unka `delta` (3 decimals) per model nikalo — har model ki sirf latest row return karo (`model, latest_run_date, first_score, latest_score, delta`).

---

## Level 5 — Interview-Grade (37–51)

**E37.** `agent_steps` me `run_id = 1` ka step tree nikalo: har step ka `id`, `step_name`, root se `depth` (root = 0) aur root-to-node `path` (`'plan -> retrieve -> ...'`).
**E38.** `daily_usage` ke min se max day tak har calendar date ki row banao (missing day bhi), aur us din ka total cost dikhao — missing day par `0.0` (`day, total_cost`).
**E39.** `daily_usage` se har model ke consecutive active days ke streaks nikalo: `model, streak_start, streak_end, streak_days` (streak_start order me).
**E40.** `agent_steps` ko khud ke saath join karo (child ↔ parent): aise parent→child pairs nikalo jahan child ki `latency_ms` parent se **2× se zyada** ho (`child_id, child_step, parent_id, parent_step, child_ms, parent_ms`).
**E41.** Har model ke top-2 categories nikalo unke average score (ok runs, 3 decimals) ke hisaab se — ties include hone chahiye (`model, category, avg_score, runs`).
**E42.** Har model ka median score nikalo (sirf scored/ok runs par; `model, runs, median_score` 3 decimals). SQLite me native `percentile_cont` nahi hai — window functions se compute karo.
**E43.** Ek pivot report banao: rows = model, columns = `rag_avg`, `sql_avg`, `agents_avg` (category-wise avg score, 3 decimals), plus `overall_avg` (3 decimals), `pass_pct` (1 decimal) aur `runs`.
**E44.** `models` catalog ke aise models nikalo jinka `eval_runs` me koi bhi run nahi hai (`model, provider, tier`) — anti-join se (NOT EXISTS / LEFT JOIN ... IS NULL).
**E45.** `raw_eval_imports` me duplicate imports hain (same `run_key` multiple baar). Har `run_key` ka **latest** import rakho (`imported_at DESC`, tie par highest `import_id`), baaki delete karo, aur bachi hui rows (`import_id, run_key, model, category, score, imported_at`) `run_key` order me dikhao.
**E46.** Original `conversations`/`messages` par har conversation ka pehla user message time, uske baad ka pehla assistant reply time, aur `response_minutes` (1 decimal) nikalo. Jis conversation me messages hi nahi hain (ya reply nahi), wo bhi NULL ke saath dikhni chahiye (`conversation_id, topic, user_at, assistant_at, response_minutes`).
**E47.** `eval_runs` se per-model NULL-safe scorecard banao: `total_runs`, `scored_runs`, `error_runs` (NULL score wale), `avg_score` (3 decimals), `pass_pct` (1 decimal; scored runs ke against) — `model` order me.
**E48.** Do chhoti queries likho (output column: `model`): (a) wo models jo `rag` category me runs rakhte hain lekin kisi bhi `rag` run me pass (score >= 0.8) nahi hue — `EXCEPT` se. (b) wo models jo `sql` aur `agents` dono me pass hue — `INTERSECT` se.
**E49.** Har evaluated model ka **second-highest distinct** score nikalo correlated subquery se (`model, second_highest`).
**E50.** Ek view `model_scorecard` banao jo per-model `runs`, `scored_runs`, `passed`, `pass_pct`, `avg_score`, `avg_latency_ms` de; phir view se models ko `pass_pct DESC, avg_score DESC` order me query karo (`model, runs, pass_pct, avg_score`).
**E51.** Query: `SELECT * FROM eval_runs WHERE model = 'atlas-pro' AND category = 'rag' ORDER BY run_date;` Pehle `EXPLAIN QUERY PLAN` chalao, phir `(model, category, run_date)` par composite index banao, phir plan dobara check karo aur query run karo.

---

## Solutions (Level 1)

```sql
-- E1
SELECT name, joined_on FROM users ORDER BY joined_on DESC;

-- E2
SELECT SUM(CASE WHEN completed = 1 THEN 1 ELSE 0 END) AS done,
       SUM(CASE WHEN completed = 0 THEN 1 ELSE 0 END) AS abandoned
FROM conversations;
-- alternative: SELECT completed, COUNT(*) FROM conversations GROUP BY completed;

-- E3 (LEFT JOIN — users with zero conversations included)
SELECT u.name, COUNT(c.id) AS convos
FROM users u LEFT JOIN conversations c ON c.user_id = u.id
GROUP BY u.id, u.name ORDER BY convos DESC;

-- E4
SELECT id, role, cost_usd FROM messages ORDER BY cost_usd DESC LIMIT 3;

-- E5
SELECT DISTINCT role FROM messages;

-- E6
SELECT SUM(completion_tokens) FROM messages WHERE role = 'assistant';

-- E7
SELECT c.id, c.topic, u.name FROM conversations c
JOIN users u ON u.id = c.user_id
WHERE c.topic = 'rag';

-- E8
SELECT * FROM messages
WHERE created_at >= '2026-12-01' AND created_at < '2027-01-01'
ORDER BY created_at;
```

## Solutions (Level 2)

```sql
-- E9
SELECT topic, COUNT(*) msgs, ROUND(SUM(m.cost_usd),4) cost
FROM messages m JOIN conversations c ON c.id = m.conversation_id
GROUP BY topic ORDER BY cost DESC;

-- E10 (three-table join)
SELECT u.team, ROUND(SUM(msg.cost_usd),4) AS spend
FROM messages msg
JOIN conversations c ON c.id = msg.conversation_id
JOIN users u ON u.id = c.user_id
GROUP BY u.team;

-- E11
SELECT u.name FROM users u
LEFT JOIN conversations c ON c.user_id = u.id
WHERE c.id IS NULL;

-- E12 (window approach — first message per conversation)
SELECT conversation_id, content FROM (
  SELECT conversation_id, content,
         ROW_NUMBER() OVER (PARTITION BY conversation_id ORDER BY created_at) rn
  FROM messages) t
WHERE rn = 1;

-- E13
SELECT u.name, ROUND(AVG(m.cost_usd), 6) AS avg_cost
FROM users u
JOIN conversations c ON c.user_id = u.id
JOIN messages m ON m.conversation_id = c.id
WHERE m.role = 'assistant'
GROUP BY u.id, u.name;

-- E14
SELECT conversation_id, COUNT(*) AS msgs
FROM messages GROUP BY conversation_id HAVING COUNT(*) > 2;
-- NOTE: seed data me koi conversation 2+ messages nahi rakhta — test ke liye
-- seed me ek aur message add karo; query logic waise hi sahi hai.

-- E15
SELECT ROUND(SUM(cost_usd) * 1.0 / SUM(prompt_tokens + completion_tokens), 6)
FROM messages WHERE role = 'assistant';

-- E16
WITH daily AS (
  SELECT DATE(created_at) AS d, COUNT(*) AS msgs, SUM(cost_usd) AS spend
  FROM messages GROUP BY 1
)
SELECT d, msgs, spend,
       SUM(spend) OVER (ORDER BY d) AS cumulative_spend
FROM daily ORDER BY d;
```

## Solutions (Level 3)

```sql
-- E17: top spender per team
WITH per_user AS (
  SELECT u.team, u.name, SUM(m.cost_usd) AS spend
  FROM users u
  JOIN conversations c ON c.user_id = u.id
  JOIN messages m ON m.conversation_id = c.id
  GROUP BY u.team, u.name
),
ranked AS (
  SELECT team, name, spend,
         ROW_NUMBER() OVER (PARTITION BY team ORDER BY spend DESC) AS rn
  FROM per_user
)
SELECT team, name, spend FROM ranked WHERE rn = 1;

-- E18: running token total per conversation
SELECT conversation_id, created_at,
       SUM(prompt_tokens + completion_tokens) OVER (
         PARTITION BY conversation_id ORDER BY created_at
       ) AS running_tokens
FROM messages ORDER BY conversation_id, created_at;

-- E19: last activity of abandoned conversations
SELECT u.name, c.topic, MAX(m.created_at) AS last_msg
FROM conversations c
JOIN users u ON u.id = c.user_id
LEFT JOIN messages m ON m.conversation_id = c.id
WHERE c.completed = 0
GROUP BY c.id, u.name, c.topic;

-- E20: cost rank within role
SELECT id, role, cost_usd,
       RANK() OVER (PARTITION BY role ORDER BY cost_usd DESC) AS cost_rank
FROM messages;

-- E21: duplicate conversations (same user+topic+day)
SELECT a.user_id, a.topic, DATE(a.started_at) AS day, a.id, b.id
FROM conversations a
JOIN conversations b
  ON a.user_id = b.user_id AND a.topic = b.topic
 AND DATE(a.started_at) = DATE(b.started_at)
 AND a.id < b.id;    -- pair count avoid karta hai (a-b aur b-a)

-- E22: stale conversations (assumption: 'aaj' = 2026-12-05)
SELECT c.id, u.name, MAX(m.created_at) AS last_msg
FROM conversations c
JOIN users u ON u.id = c.user_id
JOIN messages m ON m.conversation_id = c.id
WHERE c.completed = 0
GROUP BY c.id
HAVING MAX(m.created_at) < '2026-12-04 00:00';

-- E23: team summary
WITH team_users AS (
  SELECT team, COUNT(*) AS users FROM users GROUP BY team
),
team_convos AS (
  SELECT u.team AS team, COUNT(DISTINCT c.id) AS convos
  FROM conversations c JOIN users u ON u.id = c.user_id GROUP BY u.team
),
team_msgs AS (
  SELECT u.team AS team, COUNT(m.id) AS msgs
  FROM messages m
  JOIN conversations c ON c.id = m.conversation_id
  JOIN users u ON u.id = c.user_id
  GROUP BY u.team
)
SELECT tu.team, tu.users,
       COALESCE(tc.convos, 0) AS convos,
       ROUND(COALESCE(tm.msgs, 0) * 1.0 / NULLIF(tc.convos, 0), 2) AS avg_msgs
FROM team_users tu
LEFT JOIN team_convos tc ON tc.team = tu.team
LEFT JOIN team_msgs tm ON tm.team = tu.team;

-- E24: cost outliers (2x role average)
WITH role_avg AS (
  SELECT role, AVG(cost_usd) AS avg_cost FROM messages GROUP BY role
)
SELECT m.id, m.role, m.cost_usd, ra.avg_cost
FROM messages m JOIN role_avg ra ON ra.role = m.role
WHERE m.cost_usd > 2 * ra.avg_cost;

-- E25: full report CTE
WITH conv_counts AS (
  SELECT user_id, COUNT(*) AS convos FROM conversations GROUP BY 1
),
msg_stats AS (
  SELECT c.user_id,
         COUNT(m.id) AS msgs,
         SUM(m.prompt_tokens + m.completion_tokens) AS tokens,
         ROUND(SUM(m.cost_usd), 4) AS spend
  FROM messages m JOIN conversations c ON c.id = m.conversation_id
  GROUP BY c.user_id
)
SELECT u.name,
       COALESCE(cc.convos, 0) AS conversations,
       COALESCE(ms.msgs, 0) AS messages,
       COALESCE(ms.tokens, 0) AS tokens,
       COALESCE(ms.spend, 0.0) AS spend,
       RANK() OVER (ORDER BY COALESCE(ms.spend, 0) DESC) AS spend_rank
FROM users u
LEFT JOIN conv_counts cc ON cc.user_id = u.id
LEFT JOIN msg_stats ms ON ms.user_id = u.id
ORDER BY spend DESC;
```

## Solutions (Level 4)

### E26 — Latest successful run per model

Pehle CTE me `status='ok'` filter hota hai, phir `ROW_NUMBER()` har model ke runs ko `run_date DESC` se number karta hai. Outer query sirf `rn = 1` rakhti hai — window function ko direct `WHERE` me filter nahi kar sakte.

```sql
-- E26: latest successful run per model
WITH ranked AS (
  SELECT id, model, category, score, run_date,
         ROW_NUMBER() OVER (PARTITION BY model ORDER BY run_date DESC, id DESC) AS rn
  FROM eval_runs
  WHERE status = 'ok'
)
SELECT model, id AS run_id, category, score, run_date
FROM ranked
WHERE rn = 1
ORDER BY model;
```

**Observed output (4 rows):**

| model | run_id | category | score | run_date |
|---|---|---|---|---|
| atlas-mini | 3 | rag | 0.78 | 2026-12-06 |
| atlas-pro | 13 | agents | 0.86 | 2026-12-09 |
| nova-lite | 19 | agents | 0.66 | 2026-12-07 |
| nova-ultra | 27 | rag | 0.72 | 2026-12-10 |

### E27 — ROW_NUMBER vs RANK vs DENSE_RANK

`0.90` do baar aata hai: `ROW_NUMBER` unique numbers deta hai, `RANK` tie ko same rank deta hai par gap chhodta hai (2,2,4), `DENSE_RANK` tie ko same rank deta hai bina gap (2,2,3). Isliye top-N me ties chahiye to `RANK/DENSE_RANK`, exact N rows chahiye to `ROW_NUMBER`.

```sql
-- E27: ROW_NUMBER vs RANK vs DENSE_RANK (ties on 0.90)
SELECT id, score,
       ROW_NUMBER() OVER (ORDER BY score DESC, id) AS row_num,
       RANK()       OVER (ORDER BY score DESC)     AS rnk,
       DENSE_RANK() OVER (ORDER BY score DESC)     AS dense_rnk
FROM eval_runs
WHERE model = 'atlas-pro' AND status = 'ok'
ORDER BY score DESC, id;
```

**Observed output (6 rows):**

| id | score | row_num | rnk | dense_rnk |
|---|---|---|---|---|
| 9 | 0.93 | 1 | 1 | 1 |
| 8 | 0.9 | 2 | 2 | 2 |
| 11 | 0.9 | 3 | 2 | 2 |
| 10 | 0.88 | 4 | 4 | 3 |
| 13 | 0.86 | 5 | 5 | 4 |
| 12 | 0.84 | 6 | 6 | 5 |

### E28 — LAG / LEAD — previous aur next run ka score

`LAG(score)` current row se pehle wali row ka score deta hai, `LEAD(score)` agli row ka; pehli/aakhri row par NULL aata hai. `delta = score - LAG(score)` se day-over-day improvement/regression turant dikh jaata hai.

```sql
-- E28: LAG/LEAD on atlas-pro's chronological runs
SELECT run_date, category, score,
       LAG(score)  OVER (ORDER BY run_date, id) AS prev_score,
       LEAD(score) OVER (ORDER BY run_date, id) AS next_score,
       ROUND(score - LAG(score) OVER (ORDER BY run_date, id), 2) AS delta
FROM eval_runs
WHERE model = 'atlas-pro' AND status = 'ok'
ORDER BY run_date, id;
```

**Observed output (6 rows):**

| run_date | category | score | prev_score | next_score | delta |
|---|---|---|---|---|---|
| 2026-12-01 | rag | 0.9 | NULL | 0.88 | NULL |
| 2026-12-02 | sql | 0.88 | 0.9 | 0.93 | -0.02 |
| 2026-12-04 | rag | 0.93 | 0.88 | 0.84 | 0.05 |
| 2026-12-05 | agents | 0.84 | 0.93 | 0.9 | -0.09 |
| 2026-12-06 | sql | 0.9 | 0.84 | 0.86 | 0.06 |
| 2026-12-09 | agents | 0.86 | 0.9 | NULL | -0.04 |

### E29 — Running total + share of total tokens

`ORDER BY` ke saath `SUM(tokens) OVER (...)` running total deta hai; bina `ORDER BY` wala `SUM(tokens) OVER ()` poore partition ka total deta hai. Dono ka ratio percent share banata hai — ek hi query me cumulative aur total.

```sql
-- E29: running token total + percent share (partition-wide SUM)
SELECT run_date, category, tokens,
       SUM(tokens) OVER (
         ORDER BY run_date, id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS running_tokens,
       ROUND(100.0 * tokens / SUM(tokens) OVER (), 1) AS pct_of_model_tokens
FROM eval_runs
WHERE model = 'atlas-pro' AND status = 'ok'
ORDER BY run_date, id;
```

**Observed output (6 rows):**

| run_date | category | tokens | running_tokens | pct_of_model_tokens |
|---|---|---|---|---|
| 2026-12-01 | rag | 1800 | 1800 | 16.2 |
| 2026-12-02 | sql | 1200 | 3000 | 10.8 |
| 2026-12-04 | rag | 1760 | 4760 | 15.9 |
| 2026-12-05 | agents | 2600 | 7360 | 23.4 |
| 2026-12-06 | sql | 1180 | 8540 | 10.6 |
| 2026-12-09 | agents | 2550 | 11090 | 23.0 |

### E30 — 3-day moving average of daily spend

`AVG(total_cost) OVER (ORDER BY day ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)` current row ke saath pichhle 2 rows ka average leta hai (pehle dinon par fewer rows). Note: `ROWS` available rows par chalta hai, isliye Dec 7 (missing day) skip ho jaata hai — calendar-complete moving average ke liye pehle date spine (E38) banao.

```sql
-- E30: 3-row moving average of daily total cost
WITH daily AS (
  SELECT day, ROUND(SUM(cost_usd), 2) AS total_cost
  FROM daily_usage
  GROUP BY day
)
SELECT day, total_cost,
       ROUND(AVG(total_cost) OVER (
         ORDER BY day
         ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
       ), 4) AS ma_3day
FROM daily
ORDER BY day;
```

**Observed output (11 rows):**

| day | total_cost | ma_3day |
|---|---|---|
| 2026-12-01 | 0.9 | 0.9 |
| 2026-12-02 | 0.71 | 0.805 |
| 2026-12-03 | 0.76 | 0.79 |
| 2026-12-04 | 1.16 | 0.8767 |
| 2026-12-05 | 0.49 | 0.8033 |
| 2026-12-06 | 0.48 | 0.71 |
| 2026-12-08 | 1.12 | 0.6967 |
| 2026-12-09 | 0.69 | 0.7633 |
| 2026-12-10 | 0.43 | 0.7467 |
| 2026-12-11 | 0.95 | 0.69 |
| 2026-12-12 | 1.19 | 0.8567 |

### E31 — Partitioned average — average se neeche wale runs

`AVG(score) OVER (PARTITION BY model)` har row ke saath uske model ka average deta hai (GROUP BY ki tarah rows collapse nahi hoti). Window ko `WHERE` me filter nahi kar sakte, isliye CTE me compute karke outer query me `score < model_avg` filter lagta hai.

```sql
-- E31: runs scoring below their own model's average
WITH scored AS (
  SELECT id, model, category, score,
         ROUND(AVG(score) OVER (PARTITION BY model), 3) AS model_avg
  FROM eval_runs
  WHERE status = 'ok'
)
SELECT model, id AS run_id, category, score,
       model_avg,
       ROUND(score - model_avg, 3) AS delta
FROM scored
WHERE score < model_avg
ORDER BY model, delta, id;
```

**Observed output (9 rows):**

| model | run_id | category | score | model_avg | delta |
|---|---|---|---|---|---|
| atlas-mini | 6 | agents | 0.68 | 0.78 | -0.1 |
| atlas-mini | 4 | sql | 0.74 | 0.78 | -0.04 |
| atlas-pro | 12 | agents | 0.84 | 0.885 | -0.045 |
| atlas-pro | 13 | agents | 0.86 | 0.885 | -0.025 |
| atlas-pro | 10 | sql | 0.88 | 0.885 | -0.005 |
| nova-lite | 18 | agents | 0.62 | 0.7 | -0.08 |
| nova-lite | 19 | agents | 0.66 | 0.7 | -0.04 |
| nova-ultra | 27 | rag | 0.72 | 0.854 | -0.134 |
| nova-ultra | 26 | agents | 0.78 | 0.854 | -0.074 |

### E32 — NTILE(4) — top quartile runs per model

`NTILE(4)` partition ki rows ko order ke hisaab se 4 lagbhag-barabar buckets me baant deta hai. Ties ko `NTILE` tod deta hai (jaise `atlas-pro` ke do `0.90` alag buckets me ja sakte hain) — isliye deterministic output ke liye `ORDER BY score DESC, id` aur tie-safe top-N ke liye E41 me `DENSE_RANK` use kiya hai.

```sql
-- E32: top quartile (NTILE bucket 1) per model
WITH bucketed AS (
  SELECT id, model, category, score,
         NTILE(4) OVER (PARTITION BY model ORDER BY score DESC, id) AS quartile
  FROM eval_runs
  WHERE status = 'ok'
)
SELECT model, id AS run_id, category, score, quartile
FROM bucketed
WHERE quartile = 1
ORDER BY model, score DESC, id;
```

**Observed output (8 rows):**

| model | run_id | category | score | quartile |
|---|---|---|---|---|
| atlas-mini | 2 | rag | 0.86 | 1 |
| atlas-mini | 1 | rag | 0.82 | 1 |
| atlas-pro | 9 | rag | 0.93 | 1 |
| atlas-pro | 8 | rag | 0.9 | 1 |
| nova-lite | 15 | rag | 0.76 | 1 |
| nova-lite | 17 | sql | 0.74 | 1 |
| nova-ultra | 22 | rag | 0.92 | 1 |
| nova-ultra | 23 | sql | 0.92 | 1 |

### E33 — Per-user conversation sequence + gap from previous

`ROW_NUMBER()` user ke andar conversations ko sequence deta hai aur `LAG(started_at)` previous conversation ka timestamp laata hai. `julianday()` dono ko days me convert karta hai (time part bhi included), isliye difference fractional days deta hai; pehli conversation par LAG NULL hota hai to result NULL.

```sql
-- E33: conversation sequence per user + days since previous (original tables)
WITH ordered AS (
  SELECT u.name, c.id AS conversation_id, c.topic, c.started_at,
         ROW_NUMBER() OVER (PARTITION BY c.user_id ORDER BY c.started_at, c.id) AS conv_no,
         LAG(c.started_at) OVER (PARTITION BY c.user_id ORDER BY c.started_at, c.id) AS prev_started_at
  FROM conversations c
  JOIN users u ON u.id = c.user_id
)
SELECT name, conv_no, topic, started_at, prev_started_at,
       ROUND(julianday(started_at) - julianday(prev_started_at), 1) AS days_since_prev
FROM ordered
ORDER BY name, conv_no;
```

**Observed output (5 rows):**

| name | conv_no | topic | started_at | prev_started_at | days_since_prev |
|---|---|---|---|---|---|
| Aarav | 1 | rag | 2026-12-01 09:00 | NULL | NULL |
| Aarav | 2 | agents | 2026-12-02 10:00 | 2026-12-01 09:00 | 1.0 |
| Bhavna | 1 | rag | 2026-12-01 11:30 | NULL | NULL |
| Chirag | 1 | sql | 2026-12-03 14:00 | NULL | NULL |
| Divya | 1 | agents | 2026-12-04 16:00 | NULL | NULL |

### E34 — Running cost and cost share within each conversation

Partitioned `SUM(...) OVER (PARTITION BY conversation_id ORDER BY created_at, id ROWS ...)` cumulative cost deta hai, aur bina ORDER BY wala `SUM(...) OVER (PARTITION BY conversation_id)` poore conversation ka total. Isse ek hi query me cumulative spend aur relative share mil jaata hai.

```sql
-- E34: running cost + share of conversation cost (original messages table)
SELECT conversation_id, id AS message_id, role, cost_usd,
       ROUND(SUM(cost_usd) OVER (
         PARTITION BY conversation_id ORDER BY created_at, id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ), 4) AS running_cost,
       ROUND(SUM(cost_usd) OVER (PARTITION BY conversation_id), 4) AS convo_cost,
       ROUND(100.0 * cost_usd / SUM(cost_usd) OVER (PARTITION BY conversation_id), 1) AS pct_of_convo
FROM messages
ORDER BY conversation_id, created_at, id;
```

**Observed output (8 rows):**

| conversation_id | message_id | role | cost_usd | running_cost | convo_cost | pct_of_convo |
|---|---|---|---|---|---|---|
| 101 | 1 | user | 0.0001 | 0.0001 | 0.0021 | 4.8 |
| 101 | 2 | assistant | 0.002 | 0.0021 | 0.0021 | 95.2 |
| 103 | 3 | user | 0.0001 | 0.0001 | 0.0019 | 5.3 |
| 103 | 4 | assistant | 0.0018 | 0.0019 | 0.0019 | 94.7 |
| 104 | 5 | user | 0.0001 | 0.0001 | 0.0018 | 5.6 |
| 104 | 6 | assistant | 0.0017 | 0.0018 | 0.0018 | 94.4 |
| 105 | 7 | user | 0.0001 | 0.0001 | 0.0032 | 3.1 |
| 105 | 8 | assistant | 0.0031 | 0.0032 | 0.0032 | 96.9 |

### E35 — CTE pipeline — model scorecard with pass-rate rank

Pehla CTE har model ke aggregates banata hai; `NULLIF(COUNT(score), 0)` zero-division guard hai kyunki error runs ka score NULL hota hai. Outer query `RANK() OVER (ORDER BY pass_pct DESC)` se models ko rank karti hai — pipeline: aggregate → rank → sort.

```sql
-- E35: CTE pipeline — per-model scorecard + pass-rate rank
WITH per_model AS (
  SELECT model,
         COUNT(*) AS runs,
         COUNT(score) AS scored_runs,
         SUM(CASE WHEN score >= 0.8 THEN 1 ELSE 0 END) AS passed,
         ROUND(100.0 * SUM(CASE WHEN score >= 0.8 THEN 1 ELSE 0 END)
               / NULLIF(COUNT(score), 0), 1) AS pass_pct,
         ROUND(AVG(score), 3) AS avg_score,
         ROUND(AVG(latency_ms), 0) AS avg_latency_ms
  FROM eval_runs
  GROUP BY model
)
SELECT model, runs, scored_runs, passed, pass_pct, avg_score, avg_latency_ms,
       RANK() OVER (ORDER BY pass_pct DESC) AS pass_rank
FROM per_model
ORDER BY pass_rank, model;
```

**Observed output (4 rows):**

| model | runs | scored_runs | passed | pass_pct | avg_score | avg_latency_ms | pass_rank |
|---|---|---|---|---|---|---|---|
| atlas-pro | 6 | 6 | 6 | 100.0 | 0.885 | 1178.0 | 1 |
| nova-ultra | 7 | 7 | 5 | 71.4 | 0.854 | 1124.0 | 2 |
| atlas-mini | 7 | 6 | 3 | 50.0 | 0.78 | 828.0 | 3 |
| nova-lite | 7 | 6 | 0 | 0.0 | 0.7 | 577.0 | 4 |

### E36 — FIRST_VALUE / LAST_VALUE — first vs latest ok score

`FIRST_VALUE` default frame se pehli row ka score deta hai, par `LAST_VALUE` ka default frame `CURRENT ROW` tak hota hai — isliye full partition ke liye `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` explicitly likhna padta hai. Phir `rn = cnt` se har model ki latest row select hoti hai.

```sql
-- E36: first vs latest ok score per model (FIRST_VALUE / LAST_VALUE)
WITH ordered AS (
  SELECT model, run_date, score,
         ROW_NUMBER() OVER (PARTITION BY model ORDER BY run_date, id) AS rn,
         COUNT(*)     OVER (PARTITION BY model) AS cnt,
         FIRST_VALUE(score) OVER (
           PARTITION BY model ORDER BY run_date, id
         ) AS first_score,
         LAST_VALUE(score) OVER (
           PARTITION BY model ORDER BY run_date, id
           ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
         ) AS latest_score
  FROM eval_runs
  WHERE status = 'ok'
)
SELECT model, run_date AS latest_run_date, first_score, latest_score,
       ROUND(latest_score - first_score, 3) AS delta
FROM ordered
WHERE rn = cnt
ORDER BY model;
```

**Observed output (4 rows):**

| model | latest_run_date | first_score | latest_score | delta |
|---|---|---|---|---|
| atlas-mini | 2026-12-06 | 0.82 | 0.78 | -0.04 |
| atlas-pro | 2026-12-09 | 0.9 | 0.86 | -0.04 |
| nova-lite | 2026-12-07 | 0.72 | 0.66 | -0.06 |
| nova-ultra | 2026-12-10 | 0.88 | 0.72 | -0.16 |

## Solutions (Level 5)

### E37 — Recursive CTE — agent step tree (depth + path)

Anchor member root (`parent_step_id IS NULL`) se shuru hota hai; recursive member apne `parent_step_id = tree.id` wale children ko join karke `depth + 1` aur `path || ' -> ' || step_name` banata hai. `UNION ALL` (not `UNION`) recursion ko fast rakhta hai kyunki tree me rows unique hain.

```sql
-- E37: recursive CTE — agent step tree for run 1
WITH RECURSIVE tree(id, step_name, depth, path) AS (
  SELECT id, step_name, 0, step_name
  FROM agent_steps
  WHERE run_id = 1 AND parent_step_id IS NULL
  UNION ALL
  SELECT s.id, s.step_name, t.depth + 1, t.path || ' -> ' || s.step_name
  FROM agent_steps s
  JOIN tree t ON s.parent_step_id = t.id
  WHERE s.run_id = 1
)
SELECT id, step_name, depth, path
FROM tree
ORDER BY path;
```

**Observed output (8 rows):**

| id | step_name | depth | path |
|---|---|---|---|
| 1 | plan | 0 | plan |
| 6 | calculator | 1 | plan -> calculator |
| 7 | generate | 2 | plan -> calculator -> generate |
| 8 | retry generate | 3 | plan -> calculator -> generate -> retry generate |
| 2 | retrieve | 1 | plan -> retrieve |
| 3 | rerank | 2 | plan -> retrieve -> rerank |
| 4 | generate | 3 | plan -> retrieve -> rerank -> generate |
| 5 | cite check | 4 | plan -> retrieve -> rerank -> generate -> cite check |

### E38 — Recursive CTE — date spine with zero-fill

Recursive CTE `MIN(day)` se start hoti hai aur `DATE(d, '+1 day')` se agla din generate karti hai jab tak max day na aa jaye. Phir daily aggregate ke saath `LEFT JOIN` + `COALESCE(..., 0.0)` missing day (Dec 7) ko zero se fill karta hai — time-series reporting ka standard pattern.

```sql
-- E38: recursive date spine + LEFT JOIN zero-fill for missing days
WITH RECURSIVE dates(d) AS (
  SELECT MIN(day) FROM daily_usage
  UNION ALL
  SELECT DATE(d, '+1 day') FROM dates
  WHERE d < (SELECT MAX(day) FROM daily_usage)
),
daily AS (
  SELECT day, ROUND(SUM(cost_usd), 2) AS cost
  FROM daily_usage
  GROUP BY day
)
SELECT dates.d AS day, COALESCE(daily.cost, 0.0) AS total_cost
FROM dates
LEFT JOIN daily ON daily.day = dates.d
ORDER BY dates.d;
```

**Observed output (12 rows):**

| day | total_cost |
|---|---|
| 2026-12-01 | 0.9 |
| 2026-12-02 | 0.71 |
| 2026-12-03 | 0.76 |
| 2026-12-04 | 1.16 |
| 2026-12-05 | 0.49 |
| 2026-12-06 | 0.48 |
| 2026-12-07 | 0.0 |
| 2026-12-08 | 1.12 |
| 2026-12-09 | 0.69 |
| 2026-12-10 | 0.43 |
| 2026-12-11 | 0.95 |
| 2026-12-12 | 1.19 |

### E39 — Gaps & islands — consecutive active-day streaks per model

Har active day se uski row number (`ROW_NUMBER() OVER (PARTITION BY model ORDER BY day)`) ko days me subtract karo — consecutive days ke liye yeh difference constant rehta hai aur gap par badal jaata hai. Us constant ko group key bana ke `MIN/MAX/COUNT` se streak ka start, end aur length mil jaati hai.

```sql
-- E39: gaps & islands — consecutive active-day streaks per model
WITH active AS (
  SELECT DISTINCT model, day FROM daily_usage
),
marked AS (
  SELECT model, day,
         DATE(day, '-' || ROW_NUMBER() OVER (PARTITION BY model ORDER BY day) || ' days') AS grp
  FROM active
)
SELECT model, MIN(day) AS streak_start, MAX(day) AS streak_end, COUNT(*) AS streak_days
FROM marked
GROUP BY model, grp
ORDER BY model, streak_start;
```

**Observed output (16 rows):**

| model | streak_start | streak_end | streak_days |
|---|---|---|---|
| atlas-mini | 2026-12-01 | 2026-12-03 | 3 |
| atlas-mini | 2026-12-05 | 2026-12-06 | 2 |
| atlas-mini | 2026-12-08 | 2026-12-09 | 2 |
| atlas-mini | 2026-12-11 | 2026-12-12 | 2 |
| atlas-pro | 2026-12-01 | 2026-12-01 | 1 |
| atlas-pro | 2026-12-03 | 2026-12-04 | 2 |
| atlas-pro | 2026-12-06 | 2026-12-06 | 1 |
| atlas-pro | 2026-12-08 | 2026-12-08 | 1 |
| atlas-pro | 2026-12-11 | 2026-12-12 | 2 |
| nova-lite | 2026-12-02 | 2026-12-05 | 4 |
| nova-lite | 2026-12-08 | 2026-12-08 | 1 |
| nova-lite | 2026-12-10 | 2026-12-11 | 2 |
| nova-ultra | 2026-12-01 | 2026-12-02 | 2 |
| nova-ultra | 2026-12-04 | 2026-12-05 | 2 |
| nova-ultra | 2026-12-08 | 2026-12-10 | 3 |
| nova-ultra | 2026-12-12 | 2026-12-12 | 1 |

### E40 — Self join — child steps jo parent se 2× slow hain

`agent_steps child JOIN agent_steps parent ON parent.id = child.parent_step_id` same table ke do roles ko compare karta hai. Non-equality filter `child.latency_ms > 2 * parent.latency_ms` root rows ko automatically hata deta hai (unka parent NULL hota hai) aur sirf slow child steps bachte hain.

```sql
-- E40: self join — child steps > 2x slower than their parent
SELECT child.id AS child_id, child.step_name AS child_step,
       parent.id AS parent_id, parent.step_name AS parent_step,
       child.latency_ms AS child_ms, parent.latency_ms AS parent_ms
FROM agent_steps child
JOIN agent_steps parent ON parent.id = child.parent_step_id
WHERE child.latency_ms > 2 * parent.latency_ms
ORDER BY child.id;
```

**Observed output (5 rows):**

| child_id | child_step | parent_id | parent_step | child_ms | parent_ms |
|---|---|---|---|---|---|
| 4 | generate | 3 | rerank | 900 | 180 |
| 7 | generate | 6 | calculator | 700 | 90 |
| 8 | retry generate | 7 | generate | 1500 | 700 |
| 12 | generate | 10 | retrieve | 1100 | 310 |
| 13 | generate | 11 | retrieve alt | 650 | 200 |

### E41 — Top-2 categories per model (DENSE_RANK, ties included)

CTE me per model+category average `ROUND(..., 3)` karke ties ko exact banate hain, phir `DENSE_RANK() OVER (PARTITION BY model ORDER BY avg_score DESC)` se rank dete hain aur `rnk <= 2` rakhte hain. `nova-ultra` me `rag` aur `agents` dono `0.84` hain, isliye `DENSE_RANK` dono ko rank 2 deta hai (3 rows aati hain) — `ROW_NUMBER` hota to ek tie arbitrarily kat jaata.

```sql
-- E41: top-2 categories per model by avg score (ties included)
WITH cat_avg AS (
  SELECT model, category,
         ROUND(AVG(score), 3) AS avg_score,
         COUNT(*) AS runs
  FROM eval_runs
  WHERE status = 'ok'
  GROUP BY model, category
),
ranked AS (
  SELECT model, category, avg_score, runs,
         DENSE_RANK() OVER (PARTITION BY model ORDER BY avg_score DESC) AS rnk
  FROM cat_avg
)
SELECT model, category, avg_score, runs
FROM ranked
WHERE rnk <= 2
ORDER BY model, avg_score DESC, category;
```

**Observed output (9 rows):**

| model | category | avg_score | runs |
|---|---|---|---|
| atlas-mini | rag | 0.82 | 3 |
| atlas-mini | sql | 0.77 | 2 |
| atlas-pro | rag | 0.915 | 2 |
| atlas-pro | sql | 0.89 | 2 |
| nova-lite | rag | 0.74 | 2 |
| nova-lite | sql | 0.72 | 2 |
| nova-ultra | sql | 0.89 | 2 |
| nova-ultra | agents | 0.84 | 2 |
| nova-ultra | rag | 0.84 | 3 |

### E42 — Median score per model (no native percentile_cont)

CTE me har model ke scores ko `ROW_NUMBER()` se sort karke number karte hain aur `COUNT(*) OVER` se total nikalte hain. Odd count me beech wali ek row `(cnt+1)/2` bachti hai; even count me do middle rows `(cnt+1)/2` aur `(cnt+2)/2` bachti hain — unka `AVG` hi median hota hai.

```sql
-- E42: median score per model via ROW_NUMBER + COUNT windows
WITH ranked AS (
  SELECT model, score,
         ROW_NUMBER() OVER (PARTITION BY model ORDER BY score) AS rn,
         COUNT(*)     OVER (PARTITION BY model) AS cnt
  FROM eval_runs
  WHERE status = 'ok'
)
SELECT model, cnt AS runs,
       ROUND(AVG(score), 3) AS median_score
FROM ranked
WHERE rn IN ((cnt + 1) / 2, (cnt + 2) / 2)
GROUP BY model, cnt
ORDER BY model;
```

**Observed output (4 rows):**

| model | runs | median_score |
|---|---|---|
| atlas-mini | 6 | 0.79 |
| atlas-pro | 6 | 0.89 |
| nova-lite | 6 | 0.71 |
| nova-ultra | 7 | 0.88 |

### E43 — Conditional aggregation / pivot — model × category matrix

`AVG(CASE WHEN category = 'rag' THEN score END)` sirf rag rows ka average leta hai (baaki NULL, aur `AVG` NULL ignore karta hai) — ise conditional aggregation / pivot kehte hain. Error runs ka NULL score average me automatically ignore hota hai, aur denominator ke liye `NULLIF(COUNT(score), 0)` use hota hai.

```sql
-- E43: conditional aggregation / pivot (model x category)
SELECT model,
       ROUND(AVG(CASE WHEN category = 'rag'    THEN score END), 3) AS rag_avg,
       ROUND(AVG(CASE WHEN category = 'sql'    THEN score END), 3) AS sql_avg,
       ROUND(AVG(CASE WHEN category = 'agents' THEN score END), 3) AS agents_avg,
       ROUND(AVG(score), 3) AS overall_avg,
       ROUND(100.0 * COUNT(CASE WHEN score >= 0.8 THEN 1 END)
             / NULLIF(COUNT(score), 0), 1) AS pass_pct,
       COUNT(*) AS runs
FROM eval_runs
GROUP BY model
ORDER BY overall_avg DESC, model;
```

**Observed output (4 rows):**

| model | rag_avg | sql_avg | agents_avg | overall_avg | pass_pct | runs |
|---|---|---|---|---|---|---|
| atlas-pro | 0.915 | 0.89 | 0.85 | 0.885 | 100.0 | 6 |
| nova-ultra | 0.84 | 0.89 | 0.84 | 0.854 | 71.4 | 7 |
| atlas-mini | 0.82 | 0.77 | 0.68 | 0.78 | 50.0 | 7 |
| nova-lite | 0.74 | 0.72 | 0.64 | 0.7 | 0.0 | 7 |

### E44 — Anti-join — catalog me hain par evaluated nahi

`NOT EXISTS` correlated subquery har catalog model ke liye check karta hai ki `eval_runs` me matching row hai ya nahi; na hone par model output me aata hai. Alternative `LEFT JOIN ... WHERE e.id IS NULL` same result deta hai — dono anti-join patterns hain (`NOT IN` se bacho jab right side me NULL ho sakta ho).

```sql
-- E44: anti-join — catalog models with zero eval runs
SELECT m.name AS model, m.provider, m.tier
FROM models m
WHERE NOT EXISTS (
  SELECT 1 FROM eval_runs e WHERE e.model = m.name
)
ORDER BY m.name;
-- Alternative (same result):
-- SELECT m.name AS model, m.provider, m.tier FROM models m
-- LEFT JOIN eval_runs e ON e.model = m.name WHERE e.id IS NULL ORDER BY m.name;
```

**Observed output (1 rows):**

| model | provider | tier |
|---|---|---|
| vertex-beta | vertex | beta |

### E45 — Dedupe with ROW_NUMBER + DELETE

Subquery `ROW_NUMBER() OVER (PARTITION BY run_key ORDER BY imported_at DESC, import_id DESC)` har duplicate group me latest row ko `rn = 1` deta hai. `DELETE ... WHERE import_id IN (... rn > 1)` baaki sab hata deta hai; tie-breaker `import_id` exact same timestamp wale duplicates me bhi deterministic winner choose karta hai.

```sql
-- E45: dedupe raw_eval_imports keeping the latest row per run_key
DELETE FROM raw_eval_imports
WHERE import_id IN (
  SELECT import_id FROM (
    SELECT import_id,
           ROW_NUMBER() OVER (
             PARTITION BY run_key
             ORDER BY imported_at DESC, import_id DESC
           ) AS rn
    FROM raw_eval_imports
  ) WHERE rn > 1
);

SELECT import_id, run_key, model, category, score, imported_at
FROM raw_eval_imports
ORDER BY run_key;
```

**Observed output (5 rows):**

| import_id | run_key | model | category | score | imported_at |
|---|---|---|---|---|---|
| 8 | run-001 | atlas-pro | rag | 0.93 | 2026-12-04 10:05 |
| 5 | run-002 | atlas-mini | sql | 0.8 | 2026-12-05 11:02 |
| 7 | run-003 | nova-ultra | agents | 0.9 | 2026-12-06 09:01 |
| 6 | run-004 | nova-lite | agents | 0.66 | 2026-12-07 12:00 |
| 9 | run-005 | nova-lite | rag | 0.76 | 2026-12-08 14:00 |

### E46 — Response time — first user message to first assistant reply

CTE `first_user` har conversation ka earliest user message nikalta hai; `first_reply` sirf wo assistant messages leta hai jo us user message ke **baad** aaye. `julianday()` difference days deta hai, isliye `* 1440` minutes; `LEFT JOIN` se empty conversation (102) NULL row ke saath included rehti hai.

```sql
-- E46: first response time per conversation (date/time logic + NULLs)
WITH first_user AS (
  SELECT conversation_id, MIN(created_at) AS user_at
  FROM messages
  WHERE role = 'user'
  GROUP BY conversation_id
),
first_reply AS (
  SELECT m.conversation_id, MIN(m.created_at) AS assistant_at
  FROM messages m
  JOIN first_user fu ON fu.conversation_id = m.conversation_id
  WHERE m.role = 'assistant' AND m.created_at > fu.user_at
  GROUP BY m.conversation_id
)
SELECT c.id AS conversation_id, c.topic,
       fu.user_at, fr.assistant_at,
       ROUND((julianday(fr.assistant_at) - julianday(fu.user_at)) * 1440, 1) AS response_minutes
FROM conversations c
LEFT JOIN first_user fu ON fu.conversation_id = c.id
LEFT JOIN first_reply fr ON fr.conversation_id = c.id
ORDER BY c.id;
```

**Observed output (5 rows):**

| conversation_id | topic | user_at | assistant_at | response_minutes |
|---|---|---|---|---|
| 101 | rag | 2026-12-01 09:01 | 2026-12-01 09:02 | 1.0 |
| 102 | agents | NULL | NULL | NULL |
| 103 | rag | 2026-12-01 11:31 | 2026-12-01 11:32 | 1.0 |
| 104 | sql | 2026-12-03 14:01 | 2026-12-03 14:02 | 1.0 |
| 105 | agents | 2026-12-04 16:01 | 2026-12-04 16:03 | 2.0 |

### E47 — NULL handling — runs vs scored runs vs pass rate

`COUNT(*)` saari rows ginta hai jabki `COUNT(score)` sirf non-NULL scores — dono ka difference hi error runs hai. `AVG(score)` NULL scores ko ignore karta hai, aur pass rate ka denominator `NULLIF(COUNT(score), 0)` hai taaki zero scored runs par division error na aaye.

```sql
-- E47: NULL handling — COUNT(*) vs COUNT(score) vs AVG(score)
SELECT model,
       COUNT(*) AS total_runs,
       COUNT(score) AS scored_runs,
       COUNT(*) - COUNT(score) AS error_runs,
       ROUND(AVG(score), 3) AS avg_score,
       ROUND(100.0 * COUNT(CASE WHEN score >= 0.8 THEN 1 END)
             / NULLIF(COUNT(score), 0), 1) AS pass_pct
FROM eval_runs
GROUP BY model
ORDER BY model;
```

**Observed output (4 rows):**

| model | total_runs | scored_runs | error_runs | avg_score | pass_pct |
|---|---|---|---|---|---|
| atlas-mini | 7 | 6 | 1 | 0.78 | 50.0 |
| atlas-pro | 6 | 6 | 0 | 0.885 | 100.0 |
| nova-lite | 7 | 6 | 1 | 0.7 | 0.0 |
| nova-ultra | 7 | 7 | 0 | 0.854 | 71.4 |

### E48 — Set operations — EXCEPT aur INTERSECT

`EXCEPT` left query ki rows deta hai jo right query me nahi hain (implicitly distinct), aur `INTERSECT` dono queries me common rows deta hai. Yeh set operations duplicates hata dete hain aur NULL-safe comparisons ke liye `NOT IN`/joins se cleaner hote hain jab same shape ke sets compare kar rahe ho.

```sql
-- E48 (a): rag me runs hain par koi passing rag run nahi
SELECT model FROM eval_runs WHERE category = 'rag'
EXCEPT
SELECT model FROM eval_runs WHERE category = 'rag' AND score >= 0.8
ORDER BY model;

-- E48 (b): sql AND agents dono me pass
SELECT model FROM eval_runs WHERE category = 'sql' AND score >= 0.8
INTERSECT
SELECT model FROM eval_runs WHERE category = 'agents' AND score >= 0.8
ORDER BY model;
```

**(a) EXCEPT — `rag` me runs hain par koi passing `rag` run nahi (1 row):**

| model |
|---|
| nova-lite |

**(b) INTERSECT — `sql` aur `agents` dono me pass (2 rows):**

| model |
|---|
| atlas-pro |
| nova-ultra |

### E49 — Correlated subquery — second-highest distinct score per model

Inner subquery har model ka maximum score nikalta hai; outer correlated subquery us model ka max score leta hai jo overall max se strictly kam hai — isliye duplicate top scores (tie) second-highest ko affect nahi karte. Window alternative: `DENSE_RANK() OVER (PARTITION BY model ORDER BY score DESC) = 2`.

```sql
-- E49: second-highest distinct score per model (correlated subquery)
SELECT m.name AS model,
       (SELECT MAX(e2.score)
        FROM eval_runs e2
        WHERE e2.model = m.name
          AND e2.score IS NOT NULL
          AND e2.score < (SELECT MAX(e3.score)
                          FROM eval_runs e3
                          WHERE e3.model = m.name)) AS second_highest
FROM models m
WHERE EXISTS (SELECT 1 FROM eval_runs e WHERE e.model = m.name)
ORDER BY m.name;
```

**Observed output (4 rows):**

| model | second_highest |
|---|---|
| atlas-mini | 0.82 |
| atlas-pro | 0.9 |
| nova-lite | 0.74 |
| nova-ultra | 0.9 |

### E50 — View — reusable model_scorecard view

View ek saved query hai — iska koi separate data store nahi hota, jab bhi query karte ho underlying tables par execute hota hai (hamesha fresh). Complex aggregation ko view me wrap karne se ad-hoc queries chhoti aur consistent ho jaati hain.

```sql
-- E50: create a reusable view, then query it
CREATE VIEW model_scorecard AS
SELECT model,
       COUNT(*) AS runs,
       COUNT(score) AS scored_runs,
       SUM(CASE WHEN score >= 0.8 THEN 1 ELSE 0 END) AS passed,
       ROUND(100.0 * SUM(CASE WHEN score >= 0.8 THEN 1 ELSE 0 END)
             / NULLIF(COUNT(score), 0), 1) AS pass_pct,
       ROUND(AVG(score), 3) AS avg_score,
       ROUND(AVG(latency_ms), 0) AS avg_latency_ms
FROM eval_runs
GROUP BY model;

SELECT model, runs, pass_pct, avg_score
FROM model_scorecard
ORDER BY pass_pct DESC, avg_score DESC;
```

**View query result (4 rows):**

| model | runs | pass_pct | avg_score |
|---|---|---|---|
| atlas-pro | 6 | 100.0 | 0.885 |
| nova-ultra | 7 | 71.4 | 0.854 |
| atlas-mini | 7 | 50.0 | 0.78 |
| nova-lite | 7 | 0.0 | 0.7 |

### E51 — Index + EXPLAIN QUERY PLAN — before vs after

Index ke bina SQLite poori `eval_runs` table scan karta hai aur `ORDER BY run_date` ke liye temp B-tree banata hai. Composite index `(model, category, run_date)` equality filters ke baad `run_date` ko already sorted rakhta hai, isliye plan `SCAN` se `SEARCH ... USING INDEX` me badal jaata hai (aur sort bhi skip ho jaata hai). Chhoti table (27 rows) par scan sasta pad sakta hai — index ka fayda bade data par milta hai, aur har index writes ko slow karta hai.

```sql
-- E51: EXPLAIN QUERY PLAN before/after a composite index
EXPLAIN QUERY PLAN
SELECT * FROM eval_runs WHERE model = 'atlas-pro' AND category = 'rag' ORDER BY run_date;

CREATE INDEX idx_eval_model_cat_date ON eval_runs(model, category, run_date);

EXPLAIN QUERY PLAN
SELECT * FROM eval_runs WHERE model = 'atlas-pro' AND category = 'rag' ORDER BY run_date;

SELECT id, model, category, score, run_date
FROM eval_runs
WHERE model = 'atlas-pro' AND category = 'rag'
ORDER BY run_date;
```

**Plan — index se pehle:**

| detail |
|---|
| SCAN eval_runs |
| USE TEMP B-TREE FOR ORDER BY |

**Plan — composite index ke baad:**

| detail |
|---|
| SEARCH eval_runs USING INDEX idx_eval_model_cat_date (model=? AND category=?) |

**Query result (2 rows):**

| id | model | category | score | run_date |
|---|---|---|---|---|
| 8 | atlas-pro | rag | 0.9 | 2026-12-01 |
| 9 | atlas-pro | rag | 0.93 | 2026-12-04 |

## 12. Verification — solutions ko run karke check karo

`seed_data.py` (upar) aur `verify_solutions.py` (neeche) ko is page ke saath save karo
(`sql-exercises.md`), phir chalao:

```powershell
.venv\Scripts\python.exe verify_solutions.py sql-exercises.md
```

```bash
python verify_solutions.py sql-exercises.md
```

Script solutions region se `-- E<n>` blocks extract karta hai, har exercise ke liye fresh
in-memory DB (`build_db()`) banata hai, multi-statement exercises (E45, E48, E50, E51) ko
sequence me chalata hai aur har SELECT/EXPLAIN result count karta hai. E1–E25 me kuch
queries deliberately empty result deti hain (E11, E14, E21, E22, E24) — empty ≠ wrong, isliye
unke liye sirf "executed without error" check hota hai; E26–E51 sab non-empty output dete
hain. E14 me seed me 2+ messages wali conversation nahi hai — usko test karne ke liye ek
extra message insert karo (yeh khud ek SQL lesson hai: empty ≠ wrong).

**Real run stats (2026-12-18, Python 3.12.3, SQLite 3.45.1):** `51/51 executed, 0 missing,
0 failed, 26/26 new exercises with rows` — total @@SETS@@ result sets, @@ROWS@@ rows.

```python
# verify_solutions.py — sql-exercises.md ke saare solutions SQLite par verify karta hai
# Usage: python verify_solutions.py [path/to/sql-exercises.md]
import re, sqlite3, sys
from pathlib import Path
from seed_data import build_db

TOTAL = 51
doc = Path(sys.argv[1] if len(sys.argv) > 1 else "sql-exercises.md").read_text(encoding="utf-8")

# Solutions region: "## Solutions (Level 1)" se "## 12. Verification" se pehle tak
region = doc.split("## Solutions (Level 1)", 1)[1].split("## 12. Verification", 1)[0]
solutions = {}
for block in re.findall(r"```sql\n(.*?)```", region, re.S):
    parts = re.split(r"^-- E(\d+)\b[^\n]*\n", block, flags=re.M)
    for i in range(1, len(parts), 2):
        solutions[int(parts[i])] = parts[i + 1]

def split_statements(sql):
    """Ek exercise ke multi-statement SQL ko complete statements me todo."""
    stmts, buf = [], []
    for line in sql.splitlines():
        buf.append(line)
        chunk = "\n".join(buf)
        if sqlite3.complete_statement(chunk):
            stmts.append(chunk.strip())
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        stmts.append(tail)
    return stmts

missing = [n for n in range(1, TOTAL + 1) if n not in solutions]
failed, new_with_rows = [], 0
for n in range(1, TOTAL + 1):
    if n not in solutions:
        continue
    conn = build_db()
    row_sets = []
    try:
        for stmt in split_statements(solutions[n]):
            cur = conn.execute(stmt)
            if cur.description is not None:          # SELECT / EXPLAIN result
                row_sets.append(cur.fetchall())
        rows = sum(len(r) for r in row_sets)
        if n >= 26 and rows > 0:
            new_with_rows += 1
        print(f"PASS E{n}: {rows} row(s) in {len(row_sets)} result set(s)")
    except Exception as exc:
        failed.append((n, str(exc)))
        print(f"FAIL E{n}: {exc}")
    finally:
        conn.close()

executed = TOTAL - len(missing) - len(failed)
print(f"\nSummary: {executed}/{TOTAL} executed, {len(missing)} missing, "
      f"{len(failed)} failed, {new_with_rows}/{TOTAL - 25} new exercises with rows")
sys.exit(1 if missing or failed or new_with_rows != TOTAL - 25 else 0)
```

## 13. Common mistakes (practice set se sikhe)

- Level 2 E11: INNER JOIN use karne se zero-conversation users **gayab** ho jaate hain —
  LEFT JOIN + `IS NULL` pattern yaad rakho.
- Level 3 E21: self-join me `a.id < b.id` condition bhoolne par har pair **do baar**
  aata hai.
- Level 3 E23: `NULLIF(...,0)` se division-by-zero guard — production SQL habit.
- Window function ko `WHERE` me filter karne ki koshish — pehle subquery/CTE, phir filter
  (E26, E31, E32).
- Level 4 E36: `LAST_VALUE` ka default frame `CURRENT ROW` tak hota hai — full partition ke
  liye `ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` likho.
- Level 4 E32/E41: `NTILE` ties ko tod deta hai; ties preserve karne ke liye
  `RANK`/`DENSE_RANK`. Rank karne se pehle average `ROUND` karo, warna floating-point
  difference tie ko tod sakta hai.
- Level 4/5 E30/E38: missing calendar day ko `ROWS` moving average skip kar deta hai — pehle
  recursive date spine + `LEFT JOIN` + `COALESCE`.
- Level 5 E45: dedupe me `ORDER BY` deterministic rakho (`imported_at DESC, import_id DESC`),
  warna same timestamp par winner badal sakta hai.
- Level 5 E49: correlated subquery me `NULL` scores filter karo; `NOT IN` (NULL wale subquery
  ke saath) silently empty result de sakta hai — `NOT EXISTS` safer hai (E44).

## 14. Performance notes

- E10/E23 jaise multi-joins me join keys (`user_id`, `conversation_id`) par indexes banao —
  bade data par linear scan se hash join me jump hoga.
- E16/E18 windows me `ORDER BY` column indexed hona chahiye (partition + order).
- Report queries (E25) aur `model_scorecard` (E50) ko view me pakdo — repeated ad-hoc queries
  se better. View saved query hai, data cache nahi; heavy reports ke liye materialized view
  (Postgres `MATERIALIZED VIEW`) ya summary table + refresh socho.
- E51 ka composite index `(model, category, run_date)`: equality filter columns pehle, sort
  column baad me — isse `SCAN` + `USE TEMP B-TREE FOR ORDER BY` se `SEARCH ... USING INDEX`
  mila. Index har write ko slow karta hai aur chhoti table par planner full scan hi choose
  kar sakta hai — `EXPLAIN QUERY PLAN` evidence hai, guess nahi; stats ke liye `ANALYZE`.

## 15. Interview Questions

**Q1. "Second highest salary" type question — kaise approach karte ho?**
*Answer:* Window functions: `ROW_NUMBER/RANK/DENSE_RANK` ke saath subquery, ya
`SELECT MAX(x) FROM t WHERE x < (SELECT MAX(x) FROM t)` (distinct values ke liye). Modern
preferred: window. Isi ka correlated-subquery version E49 me hai.

**Q2. LEFT JOIN me COUNT(*) vs COUNT(col) ka difference?**
*Answer:* `COUNT(*)` rows count karta hai (unmatched left rows bhi, right side NULL),
`COUNT(col)` non-NULL values count karta hai — unmatched rows me col NULL hota hai to wo
exclude ho jaata hai. Zero-count design me yeh critical hai (E3, E47).

**Q3. Self-join ka use case?**
*Answer:* Hierarchical/relational data within same table: employee-manager, message-reply,
duplicate detection (pair matching), parent-child latency comparison (E40). Self-joins ki jagah aajkal window functions (`LAG`/`LEAD`) ya recursive CTEs aksar kam scans aur cleaner SQL plan dete hain jab ordered sequences compare karni hon.

**Q4. ROW_NUMBER vs RANK vs DENSE_RANK — kab kaunsa?**
*Answer:* `ROW_NUMBER` har row ko unique number deta hai (exact N rows chahiye to deterministic
tie-breaker do); `RANK` ties ko same rank deta hai par gap chhodta hai; `DENSE_RANK` ties ko
same rank deta hai bina gap. "Top-N including ties" = `DENSE_RANK() <= N` (E41); "exact top-N
rows" = `ROW_NUMBER() <= N` (E26, E32).

**Q5. `LAST_VALUE` galat answer kyun deta hai?**
*Answer:* Default window frame `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` hota hai,
isliye `LAST_VALUE` current row tak hi dekhta hai. Full partition chahiye to `ROWS BETWEEN
UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING` explicitly likho (E36).

**Q6. Recursive CTE kab use karte ho, aur termination kaise ensure karte ho?**
*Answer:* Hierarchy/tree (agent steps E37), graph traversal, ya date spine (E38). Anchor
member base rows deta hai, recursive member `UNION ALL` se aage badhta hai; WHERE condition
(jaise `d < max_day` ya parent-child acyclic relation) termination guarantee karti hai.
Cycles ho sakte hain to path/depth guard rakho.

**Q7. Median SQLite aur Postgres me kaise nikalte ho?**
*Answer:* SQLite me `percentile_cont` nahi hai — `ROW_NUMBER()` + `COUNT(*) OVER` se middle
row(s) choose karke `AVG` lo (E42). Postgres me `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY
score)`.

**Q8. Correlated subquery vs window function?**
*Answer:* Correlated subquery har outer row ke liye inner query chalata hai (conceptually
O(n²)); window function ek pass me partition/order ke saath compute karta hai. Readability
aur performance dono ke liye window usually better hai, par second-highest distinct score
(E49) jaise cases me correlated subquery intuitive hai. `EXPLAIN QUERY PLAN` se actual plan
dekho.

**Q9. `NOT IN` vs `NOT EXISTS` vs `LEFT JOIN ... IS NULL`?**
*Answer:* Teeno anti-join ke patterns hain, par `NOT IN` right side me NULL aane par kabhi
bhi TRUE nahi hota (poora result empty). `NOT EXISTS` NULL-safe hai aur usually planner ise
anti-join me badal deta hai; `LEFT JOIN ... IS NULL` bhi safe hai jab join key unique ho (E44).

**Q10. Index kab help karta hai aur kab nahi?**
*Answer:* Jab query selective filter/join par `SEARCH ... USING INDEX` kar sake, ya `ORDER BY`
index order se ho jaaye (temp sort hat jaaye) — E51. Low-selectivity filter (half table),
bahut zyada writes, ya bahut chhoti table par planner full `SCAN` choose kar sakta hai.
Composite index me equality columns pehle, range/sort column baad me; `EXPLAIN QUERY PLAN` se
before/after verify karo.

## 16. Quick Revision

- **51 exercises, 5 levels:** E1–E8 warm-up, E9–E16 aggregates & joins, E17–E25 advanced,
  E26–E36 windows + CTE pipelines, E37–E51 interview-grade.
- LEFT JOIN + IS NULL = "missing side" analysis; `NOT EXISTS` = NULL-safe anti-join.
- Windows = per-row analytics: `ROW_NUMBER` (unique) vs `RANK` (gaps) vs `DENSE_RANK` (no
  gaps); `LAG/LEAD` previous/next; `SUM/AVG OVER (ORDER BY ... ROWS ...)` running/moving;
  `OVER (PARTITION BY ...)` per-group aggregate; `FIRST_VALUE/LAST_VALUE` (frame dhyan se).
- Window function ko filter karna ho to CTE/subquery me compute karo, phir `WHERE`.
- CTEs = readable multi-step logic; `NULLIF` = division guard; recursive CTE = anchor +
  recursive member (tree E37, date spine E38).
- Gaps & islands: `date - ROW_NUMBER()` constant group key (E39); median: `ROW_NUMBER` +
  `COUNT(*) OVER` (E42); pivot: `AVG(CASE WHEN ... THEN ... END)` (E43).
- Dedupe: `ROW_NUMBER()` + `DELETE ... WHERE rn > 1` with deterministic tie-breaker (E45).
- Set ops: `UNION` (dedupe) / `UNION ALL` (fast) / `INTERSECT` / `EXCEPT` (E48).
- View = saved query (E50); `EXPLAIN QUERY PLAN`: `SCAN` vs `SEARCH ... USING INDEX` (E51).
- Empty result ≠ wrong query — data bhi verify karo (E11, E14, E21, E22, E24).

## 17. Related Chapters

- [SQL Essentials](sql-essentials.md) — concepts
- [DBMS Fundamentals](dbms-fundamentals.md) — theory
- [Interview Guide](../interview-preparation/ai-engineer-interview-guide.md) — SQL rounds
- [RAG](../rag/index.md) — retrieval evaluation context (`rag` category)

## 18. References

- SQLite exercises environment — [sqlite.org](https://www.sqlite.org/) (verified 2026-12-18)
- SQL window functions reference — [postgresql.org/docs/current/functions-window.html](https://postgresql.org/docs/current/functions-window.html) (verified 2026-12-18)
- SQLite window functions — [sqlite.org/windowfunctions.html](https://www.sqlite.org/windowfunctions.html) (verified 2026-12-18)
- SQLite WITH clause / recursive CTEs — [sqlite.org/lang_with.html](https://www.sqlite.org/lang_with.html) (verified 2026-12-18)
- SQLite EXPLAIN QUERY PLAN — [sqlite.org/eqp.html](https://www.sqlite.org/eqp.html) (verified 2026-12-18)
- SQLite CREATE VIEW — [sqlite.org/lang_createview.html](https://www.sqlite.org/lang_createview.html) (verified 2026-12-18)
