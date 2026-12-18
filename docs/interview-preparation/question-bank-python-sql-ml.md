---
title: Question Bank — Python, SQL, FastAPI, ML & System Design
description: Backend, Python concurrency, Pydantic, SQL window functions, ML metrics, and AI system design interview Q&As.
tags: [interview, python, sql, fastapi]
status: evergreen
difficulty: intermediate
---

# 💻 Interview Question Bank — Python, SQL, FastAPI, ML & System Design

**Q1. Python me `async def` vs `def` FastAPI routes kab use karte hain?**
*Answer:* Non-blocking async clients (`httpx.AsyncClient`, `asyncpg`) ke liye `async def`; blocking sync libraries (`sqlite3`, `requests`) ke liye plain `def` taaki FastAPI threadpool use kare aur event loop freeze na ho.

**Q2. Python GIL LLM backend concurrency ko kaise affect karta hai?**
*Answer:* Network/DB waits ke dauran GIL release hota hai isliye `asyncio` aur threads high concurrency dete hain; pure Python CPU work ke liye `ProcessPoolExecutor` chahiye.

**Q3. FastAPI me `from __future__ import annotations` ke saath nested `Annotated[T, Depends(...)]` bug kya hai?**
*Answer:* Function ke andar local type alias stringified annotation resolve karte waqt module globals me nahi milta aur `422` de deta hai — `Annotated` dependency aliases hamesha module scope par rakho.

**Q4. SQL query logical execution order kya hai?**
*Answer:* `FROM` → `JOIN` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `DISTINCT` → `ORDER BY` → `LIMIT`.

**Q5. `ROW_NUMBER()` vs `RANK()` vs `DENSE_RANK()` me difference?**
*Answer:* Tie scores `[10, 10, 8]` par `ROW_NUMBER` `1,2,3`, `RANK` `1,1,3` (skips 2), aur `DENSE_RANK` `1,1,2` (no gap) deta hai.

**Q6. Composite index `(tenant_id, created_at)` vs `(created_at, tenant_id)` me difference?**
*Answer:* Equality predicate (`tenant_id = ?`) pehle aur range/sort (`created_at >= ?`) baad me rakhne se B-Tree tight range scan karta hai.

**Q7. Imbalanced dataset (99% negative, 1% positive) par Precision, Recall, F1 kyun dekhte hain?**
*Answer:* Dummy all-negative model bhi 99% accuracy paa lega; Precision (false alarm cost) aur Recall (missed positives cost) real utility batate hain.

**Q8. ML pipelines me data leakage ka ek real example aur fix?**
*Answer:* Full dataset par `StandardScaler().fit()` karke phir train/test split karna. Fix: split pehle, preprocessing `sklearn.pipeline.Pipeline` ke andar sirf train fold par fit!

**Q9. LLM API gateway me Nginx `proxy_buffering off` kyun lagate hain?**
*Answer:* Default proxy response buffer karta hai jisse SSE tokens real-time stream hone ke bajaye chunks me delay ho jaate hain.

**Q10. Distributed sliding-window rate limiter Redis me atomic kaise banate hain?**
*Answer:* `ZSET` timestamps par `ZREMRANGEBYSCORE` + `ZCARD` + `ZADD` ko single Lua script me execute karke race conditions avoid karte hain.

**Q11. Cache invalidation RAG me stale citations kaise rokta hai?**
*Answer:* Har `ingest`, `sync`, ya `delete` par tenant cache namespace invalidate ya index revision bump karte hain.

**Q12. Idempotency key distributed queues aur tool calls me kyun zaroori hai?**
*Answer:* Network timeout par retry aane se same write/charge duplicate na ho — server `idempotency_key` dekh kar stored outcome wapas deta hai.

**Q13. HTTP `401` vs `403` vs `429` vs `503` handling difference?**
*Answer:* `401/403` auth failures fail fast (never retry); `429` respects `Retry-After` backoff; `503` retries with jittered exponential backoff + circuit breaker.

**Q14. Docker multi-stage build aur non-root `USER` kyun use karte hain?**
*Answer:* Build compilers final image se hat kar image size aur CVE surface kam hoti hai; non-root user container breakout blast radius restrict karta hai.

**Q15. System design capacity check: 10M vectors × 768 dims (`fp16`) RAM kitni hogi?**
*Answer:* `768 × 2 B = 1.5 KB/vec` → `10M × 1.5 KB ≈ 15 GB` raw; `~1.5×` HNSW overhead ke saath `~22–25 GB` RAM.

**Related:** [Question Bank: LLMs & RAG](question-bank-llm-rag-agents.md) · [Mock Interview](mock-interview.md)
