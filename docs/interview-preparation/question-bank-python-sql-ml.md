---
title: Question Bank — Python, SQL, FastAPI & ML (60 Q&As)
description: 60 high-frequency Python internals, asyncio, Pydantic, SQL window functions, FastAPI, ML metrics, and AI system design Q&As with Hinglish model answers and follow-ups.
tags: [interview, python, sql, fastapi, ml]
status: evergreen
difficulty: intermediate
---

# Interview Question Bank — Python, SQL, FastAPI, ML & System Design (60 Q&As)

Yeh bank backend, data, aur core ML rounds cover karta hai — aur har Q&A seedha [Flashcards Trainer](../flashcards.md) aur [Mock Interview Simulator](mock-interview.md) me sync hota hai!

---

## 1. Python, Concurrency & Testing (Q1–Q18)

**Q1. FastAPI routes me `async def` vs plain `def` kab use karte hain aur event loop block kaise hota hai?**
*Answer:* Non-blocking async libraries (`httpx.AsyncClient`, `asyncpg`, `asyncio.sleep`) ke liye `async def` use karo taaki ek event loop hazaaron concurrent I/O waits handle kare; agar uske andar synchronous `requests.get()` ya heavy CPU loop chala doge toh poora worker thread freeze ho jaayega. Blocking sync I/O (`sqlite3`, blocking SDKs) ko plain `def` me rakho taaki FastAPI usse AnyIO worker threadpool par offload kare. **Follow-up:** Async route me heavy CPU parsing run karni pade toh? `asyncio.to_thread` ya dedicated worker process pool use karo. `[tags: python, fastapi]`

**Q2. Python GIL (Global Interpreter Lock) `threading`, `asyncio` aur `multiprocessing` ko kaise affect karta hai?**
*Answer:* Standard CPython me GIL ek waqt par ek hi thread ko Python bytecode execute karne deta hai, isliye multi-threading CPU-bound loops ko speed up nahi karta par network/disk I/O wait ke dauran GIL release hone se I/O concurrency deta hai. `asyncio` single-threaded cooperative scheduling se thousands of sockets cleanly manage karta hai, jabki true CPU parallelism ke liye `multiprocessing` alag processes spawn karta hai. **Follow-up:** PyTorch / NumPy GIL ke bawajood fast kaise chalte hain? Unke C/CUDA kernels C-level compute ke dauran GIL release kar dete hain. `[tags: python, concurrency]`

**Q3. `asyncio.gather` vs `asyncio.TaskGroup` (Python 3.11+) error handling me kya difference hai?**
*Answer:* `asyncio.gather(*tasks)` default par pehli exception aane ke baad bhi baaki background tasks cancel nahi karta jisse dangling connections leak ho sakte hain unless manual cleanup likha jaaye. Python 3.11+ ka `async with asyncio.TaskGroup()` structured concurrency deta hai: kisi ek task ke fail hote hi baaki sibling tasks cleanly cancel hote hain aur saare errors `ExceptionGroup` me milte hain. **Follow-up:** Partial results rakhne hon toh? `gather(..., return_exceptions=True)` ya explicit per-task exception capture use karo. `[tags: python, asyncio]`

**Q4. High-concurrency LLM batch calls me `asyncio.Semaphore` backpressure kyun lagate hain?**
*Answer:* Agar 500 documents ek saath `asyncio.gather` se embed ya summarize karoge toh turant connection pool exhaust aur upstream `429 Too Many Requests` cascade ho jaata hai. `async with asyncio.Semaphore(max_in_flight):` active coroutines ko bounded rakhta hai, memory control me rehti hai, aur retry budgets waste nahi hote. **Follow-up:** Sirf concurrency limit kaafi hai agar per-minute rate limit strict ho? Nahi — concurrency ke saath token-bucket pacing ya `Retry-After` backoff lagana padta hai. `[tags: python, asyncio]`

**Q5. Python Generators (`yield`) vs List comprehensions RAG ingestion me memory kaise bachate hain?**
*Answer:* List comprehension poore parsed dataset ya million chunk strings ko ek saath RAM me allocate karta hai, jo bade document dumps par OOM crash kara deta hai. Generator (`yield`) lazy evaluation use karke ek waqt par ek hi item memory me laata hai, isliye file streaming, SSE line iteration, aur batched database cursors O(1) memory footprint me chalte hain. **Follow-up:** Generator dubara iterate kyun nahi hota? Exhaust hone ke baad state finish ho jaati hai — function ko factory ki tarah re-call karna padta hai. `[tags: python, memory]`

**Q6. Mutable default arguments (`def f(items=[])`) Python me silent production bugs kaise create karte hain?**
*Answer:* Python default parameter expressions function definition time par sirf **ek baar** evaluate karta hai, har call par nahi; isliye function body me `items.append(...)` karne par saare future callers aur tenants ek hi shared list mutate karne lagte hain. Safe pattern hamesha `items: list[str] | None = None` lekar inside `if items is None: items = []` (ya dataclass `field(default_factory=list)`) banana hai. **Follow-up:** Pydantic models me kya hota hai? Pydantic `default_factory=list` safe copy deta hai. `[tags: python, pitfalls]`

**Q7. Pydantic v2 API boundary validation aur `BaseModel` vs `@dataclass(frozen=True)` choice kaise karte hain?**
*Answer:* Untrusted external JSON (FastAPI request bodies, LLM structured outputs, env configs) par Pydantic v2 Rust-backed coercion, strict validators, aur clean `422` error schemas deta hai. Internal domain objects jo already validated data carry karte hain (e.g., chunk records, settings snapshots) unke liye zero-overhead `dataclass(frozen=True, slots=True)` fast aur hashable rehta hai. **Follow-up:** Pydantic `model_validate_json` vs `json.loads` + `model_validate`? `model_validate_json` seedha Rust me parse+validate karke redundant Python dicts skip karta hai. `[tags: python, pydantic]`

**Q8. API secrets aur signatures compare karne me `==` ki jagah `hmac.compare_digest` kyun zaroori hai?**
*Answer:* Normal string `a == b` pehle mismatching character milte hi turant return ho jaata hai, jisse statistical timing side-channel measurements ke through attacker secret key byte-by-byte guess kar sakta hai. `hmac.compare_digest(a, b)` fixed-time comparison run karke character position leakage eliminate karta hai; HMAC auth aur API keys ke liye yeh mandatory practice hai. **Follow-up:** Lengths different hon toh? Dono inputs ko pehle hash ya UTF-8 encode karke `compare_digest` pass karo taaki safe constant-time check rahe. `[tags: python, security]`

**Q9. `httpx.AsyncClient` har request me create karne ke bajay app lifespan me reuse kyun karte hain?**
*Answer:* Har LLM request ke andar naya `AsyncClient` kholne se har call par fresh TCP + TLS handshake overhead (~50–150ms) lagta hai aur ephemeral sockets `TIME_WAIT` exhaust kar sakte hain. FastAPI `lifespan` me shared `AsyncClient` rakhne se HTTP/1.1 keep-alive ya HTTP/2 connection pool reuse hota hai aur graceful shutdown par connections cleanly close hote hain. **Follow-up:** `httpx.Timeout` default par kya set karna chahiye? Explicit `connect`, `read` (streaming ke liye safe upper bound), `write`, aur `pool` timeouts. `[tags: python, fastapi]`

**Q10. `functools.lru_cache` ke 3 hidden traps kya hain async aur multi-tenant Python code me?**
*Answer:* Pehla: `lru_cache` `async def` coroutine object cache kar leta hai jisse second await par `RuntimeError: cannot reuse already awaited coroutine` aata hai. Doosra: global unbounded/shared cache bina tenant key ke cross-tenant data leak karta hai, aur teesra: instance methods par lagane se `self` reference retain hokar objects garbage collect nahi ho paate. **Follow-up:** Instance par safe cache kaise rakhein? `self` ke bahar explicit TTL dict ya weakref-safe module helper use karo. `[tags: python, caching]`

**Q11. Structural Subtyping (`typing.Protocol`) inheritance (`abc.ABC`) se cleaner mock testing kaise deta hai?**
*Answer:* `Protocol` duck typing ko static type checkers (`mypy`/`pyright`) ke saath formalize karta hai — kisi mock class ya third-party adapter ko base class inherit karne ki zaroorat nahi hoti, bas matching method signature kaafi hota hai. Isse production `NvidiaEmbeddings` aur test `HashEmbeddings` tightly coupled hierarchy ke bina cleanly swap ho jaate hain. **Follow-up:** Runtime par `isinstance` check karna ho toh? `@runtime_checkable` decorator lagao (with method-presence caveat). `[tags: python, typing]`

**Q12. Python `contextvars.ContextVar` async apps me `X-Request-ID` tracing safely kaise carry karta hai?**
*Answer:* Traditional `threading.local()` multiple concurrent async coroutines ek hi OS thread par switch hone ki wajah se request IDs mix kar deta hai. `ContextVar` har `asyncio` task ke logical execution context se bound rehta hai, isliye middleware se set kiya `request_id` aur `tenant_id` automatically deep async log records aur downstream headers me leak-free propagate hota hai. **Follow-up:** Logging formatter me kaise inject karein? Custom `logging.Filter` ya `structlog` processor `ctx.get()` read karke har log JSON me chipka deta hai. `[tags: python, observability]`

**Q13. Context Managers (`with` / `contextlib.asynccontextmanager`) resource leaks kaise prevent karte hain?**
*Answer:* File handles, database transactions, aur locks agar explicit `close()` par bharosa karein toh intermediate exception par open reh kar descriptor leak aur deadlocks kar dete hain. Context manager `__exit__` / `__aexit__` exception hone par bhi guaranteed cleanup run karta hai; dynamic number of resources ke liye `ExitStack` / `AsyncExitStack` stack cleanly unwind karta hai. **Follow-up:** `try/finally` se context manager kyun prefer hota hai? Reusable lifecycle encapsulation aur composition (`AsyncExitStack`) clean rehta hai. `[tags: python, architecture]`

**Q14. Pytest me `monkeypatch`, `tmp_path` aur `@pytest.mark.parametrize` test quality kaise badhate hain?**
*Answer:* `monkeypatch.setenv` aur `setattr` global env ya imports ko test scope khatam hote hi automatically restore karke flaky order-dependent suites rokte hain. `tmp_path` har test ko isolated temporary SQLite/filesystem directory deta hai, aur `@pytest.mark.parametrize` edge cases (empty string, null byte, path traversal variants) concise table me cover karta hai. **Follow-up:** Real API tests CI ko slow/costly na karein isliye kya pattern lagate hain? `@pytest.mark.live` marker jo key missing hone par skip ho. `[tags: python, testing]`

**Q15. Python memory leak debugging me reference cycles, `gc` aur `tracemalloc` kaise use karte hain?**
*Answer:* Production workers me memory grow ho rahi ho toh unbounded module-level caches, unclosed streams, ya `__del__` / callback reference cycles common culprits hote hain. `tracemalloc.take_snapshot()` snapshots diff karke exactly bata deta hai kaunsi file/line par allocations badh rahi hain, aur `weakref` ya bounded `deque`/LRU cache un references ko release kar deta hai. **Follow-up:** `del obj` turant OS ko memory wapas kyun nahi deta? Python reference count zero hone par allocator arena reuse ke liye hold kar sakta hai. `[tags: python, memory]`

**Q16. Shallow copy (`copy.copy`) vs Deep copy (`copy.deepcopy`) nested config ya graph state dicts me kya bug la sakta hai?**
*Answer:* `list(d)` ya `dict.copy()` sirf outer container duplicate karta hai par andar ke nested lists/dicts ke references share rehte hain, isliye ek request ki mutation doosre LangGraph state snapshot ko silently corrupt kar sakti hai. `deepcopy` ya immutable tuples/`frozen` dataclasses share-by-mutation bugs completely eliminate karte hain. **Follow-up:** Performance cost zyada ho toh? Structural sharing ya copy-on-write on modified nested branches use karo. `[tags: python, bugs]`

**Q17. `src/` package layout + `pythonpath = ["src"]` flat repo root layout se kyun better hota hai?**
*Answer:* Flat layout me repo root `sys.path` me hone par pytest accidental editable-install missing bugs chhupa deta hai (tests local folder se import kar lete hain par packaged wheel toot jaata hai). `src/` layout force karta hai ki package cleanly installed ya configured `pythonpath` se import ho aur tests root scripts se namespace clash na karein. **Follow-up:** Packaging verify karne ka fast check? Editable install ke bina `pip wheel` / isolated venv me smoke import chalao. `[tags: python, packaging]`

**Q18. Python `is` vs `==` comparison ka subtle integer/string interning trap kya hai?**
*Answer:* `==` value equality check karta hai jabki `is` memory identity (`id(a) == id(b)`) compare karta hai; small integers (`-5..256`) aur short interned identifiers par `is` aksar galti se `True` dekar test pass kara deta hai par real runtime strings par `False` dega. `is` sirf singleton checks (`is None`, `is True`) ke liye reserve rakhna chahiye. **Follow-up:** Custom object me `==` kaise work karta hai? `__eq__` override na ho toh object identity par fallback hota hai. `[tags: python, fundamentals]`

---

## 2. SQL, Indexing, SQLite & Vector Data Modeling (Q19–Q32)

**Q19. `ROW_NUMBER()`, `RANK()` aur `DENSE_RANK()` ties hone par kaise behave karte hain aur interview example kya hai?**
*Answer:* Same metric ties par `ROW_NUMBER()` arbitrary unique sequential ranks (`1, 2, 3`) deta hai, `RANK()` ties ko same rank dekar next skip karta hai (`1, 1, 3`), aur `DENSE_RANK()` bina gap ke rank badhata hai (`1, 1, 2`). "Top-3 distinct salaries per department" puchne par `DENSE_RANK() OVER (PARTITION BY dept_id ORDER BY salary DESC) <= 3` exact answer deta hai. **Follow-up:** Ties break deterministic kaise banayein `ROW_NUMBER` me? `ORDER BY metric DESC, id ASC` tie-breaker add karke. `[tags: sql, windows]`

**Q20. SQL execution order (`FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT`) interview queries me kyun matter karta hai?**
*Answer:* `WHERE` row-level filtering group banne se pehle karta hai aur aggregates (`SUM`, `COUNT`) allow nahi karta, jabki `HAVING` `GROUP BY` ke baad aggregated buckets filter karta hai. Isi execution order ki wajah se `SELECT` me bana alias `WHERE` me kaam nahi karta unless CTE ya subquery wrap kiya jaaye. **Follow-up:** `WHERE` me pre-filter karna `HAVING` se faster kyun hota hai? Group sort/hash banne se pehle hi irrelevant rows discard ho jaati hain. `[tags: sql, fundamentals]`

**Q21. Composite B-Tree index `INDEX (tenant_id, created_at)` par query कब index use karegi aur kab full table scan karegi?**
*Answer:* Leftmost-prefix rule ke mutabik `WHERE tenant_id = ?` aur `WHERE tenant_id = ? AND created_at > ?` fast index seek use karenge, par sirf `WHERE created_at > ?` ya `WHERE YEAR(created_at) = 2026` B-tree ordering use nahi kar paayenge. Columns par function wrap karne ki jagah sargable range (`created_at >= '2026-01-01' AND created_at < '2027-01-01'`) likhna zaroori hai. **Follow-up:** Covering index kya hota hai? Jab saari `SELECT` columns index leaf me hi mil jaayein bina main table lookup ke. `[tags: sql, indexing]`

**Q22. `OFFSET/LIMIT` pagination large tables par slow kyun hota hai aur Keyset (cursor) pagination kaise fix karti hai?**
*Answer:* `OFFSET 100000 LIMIT 20` database ko pehle 100,020 rows scan aur discard karne par majboor karta hai, jisse latency linearly badhti hai aur live inserts par duplicate/skipped items aate hain. Keyset pagination last seen `(created_at, id)` cursor pass karke `WHERE (created_at, id) < (?, ?) ORDER BY created_at DESC, id DESC LIMIT 20` se constant O(log N) seek time deti hai. **Follow-up:** Keyset pagination ka UI trade-off? Direct "Jump to Page 47" button ke bajay Next/Prev infinite cursor natural hota hai. `[tags: sql, performance]`

**Q23. Cohort retention aur consecutive login streaks SQL window functions (`LAG` / `DATE` gap-and-island) se kaise nikalte hain?**
*Answer:* User events ko deduplicate karke har row par `ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY activity_date)` subtract karne se (`activity_date - row_num days`) consecutive active dinon ko ek constant island key mil jaati hai. Month-over-month spend ya session diffs ke liye `LAG(val) OVER (PARTITION BY user_id ORDER BY ts)` self-join ki complexity eliminate karta hai. **Follow-up:** Same din ke multiple logins streak tod sakte hain? Pehle `SELECT DISTINCT user_id, DATE(ts)` deduplicate karna zaroori hai. `[tags: sql, analytics]`

**Q24. N+1 query problem backend/ORM me kaise paida hota hai aur kaise fix karte hain?**
*Answer:* Agar pehle 100 documents fetch karne ki 1 query chale aur phir loop ke andar har document ke chunks ya tags ke liye 100 alag SQL queries fire hon toh latency network roundtrips se explode ho jaati hai. Fix hai `JOIN`, `WHERE doc_id IN (...)` batched query, ya SQLAlchemy `selectinload`/`joinedload` use karke constant 1–2 roundtrips me data laana. **Follow-up:** One-to-many join me duplicate parent rows ka issue? `selectinload` (2 clean queries) payload bloat avoid karta hai. `[tags: sql, backend]`

**Q25. SQLite production AI prototypes me kab sahi choice hai aur kab Postgres par move karna chahiye?**
*Answer:* Single-node RAG services, embedded caches, aur CI/local portability ke liye WAL-mode (`PRAGMA journal_mode=WAL`) SQLite concurrent readers aur ek writer ko microsecond local latency ke saath zero ops cost par serve karta hai. Jab multiple horizontal app replicas ko shared concurrent writes, row-level locks, ya `pgvector` HNSW indexes chahiye tab Postgres migrate karo. **Follow-up:** WAL mode enable na karne par concurrent reads fail kyun hote hain? Default rollback journal read-vs-write lock contention aur `database is locked` errors deta hai. `[tags: sql, sqlite]`

**Q26. Idempotent `UPSERT` (`ON CONFLICT DO UPDATE`) aur optimistic concurrency control race conditions kaise rokte hain?**
*Answer:* Pehle `SELECT` phir `INSERT` karne par parallel workers `IntegrityError` ya duplicate rows create karte hain (TOCTOU race). Atomic `INSERT INTO docs (...) VALUES (...) ON CONFLICT(tenant_id, doc_hash) DO UPDATE SET ...` single transaction me safe re-runs deta hai, aur `WHERE version = expected_version` stale concurrent overwrites reject karta hai. **Follow-up:** Update no-op ho jab hash same ho? `WHERE excluded.content_hash != docs.content_hash` avoid karta hai unnecessary index bloat. `[tags: sql, concurrency]`

**Q27. `EXPLAIN QUERY PLAN` / `EXPLAIN ANALYZE` output me sabse pehle kaunse red flags dekhte ho?**
*Answer:* Sabse pehle large tables par `Seq Scan` / `SCAN TABLE`, row estimate vs actual row mismatch (stale `ANALYZE` stats), disk `Sort` spills, aur nested loops over thousands of outer rows flag hote hain. Index add karne ya query rewrite ke baad actual execution buffer reads aur time verify karo na ki sirf synthetic small-table feel par. **Follow-up:** Chhoti 50-row table par Postgres `Seq Scan` kyun chunta hai? Random index I/O se sequential page read faster hota hai. `[tags: sql, optimization]`

**Q28. `pgvector` HNSW vs IVFFlat vs dedicated Vector DB (Qdrant/Milvus) architecture kab choose karte hain?**
*Answer:* Jab corpus millions tak hai aur relational ACL joins (`tenants`, `folders`, `roles`) critical hon toh Postgres + `pgvector` HNSW ACID transactions aur single-DB simplicity deta hai bina two-DB sync drift ke. Tens/hundreds of millions vectors, extreme QPS, aur specialized quantization/sharding requirements par dedicated engine (Qdrant/Milvus/OpenSearch) justify hota hai. **Follow-up:** `pgvector` HNSW build slow ho toh? Pehle bulk load data karo, phir higher `maintenance_work_mem` set karke index create karo. `[tags: databases, rag]`

**Q29. Parameterized queries (`?` / `$1`) f-string escaping se SQL injection kaise rokti hain?**
*Answer:* F-string interpolation user string ko SQL grammar tokens ke saath mix kar deta hai jisse `' OR '1'='1` ya stacked statements query structure badal dete hain. Parameterized bound parameters query AST compile hone ke baad data values ko strict literal values ki tarah bind karte hain, jisse input kabhi executable SQL commands nahi ban sakta. **Follow-up:** Dynamic column sort (`ORDER BY col`) bound parameter se kyun nahi chal sakta? Identifiers bind nahi hote — strictly server-side allowlist dict (`ALLOWED_SORT[col]`) map karo. `[tags: sql, security]`

**Q30. Multi-tenant data isolation options (Shared Table vs Schema-per-Tenant vs DB-per-Tenant) kaise compare hote hain?**
*Answer:* Shared tables with mandatory `tenant_id` predicates (plus Postgres Row-Level Security fallback) thousands of tenants ke liye minimal ops aur connection-pool cost deti hai. Schema/DB-per-tenant strong blast-radius isolation aur easy tenant offboarding deta hai par schema migrations aur connection pooling (`PgBouncer`) heavy ho jaate hain. **Follow-up:** Shared-table design ka sabse bada risk? Developer ek `WHERE` clause bhool jaaye — Postgres RLS + integration cross-tenant tests mandatory hain. `[tags: databases, multitenancy]`

**Q31. `UNION` vs `UNION ALL` performance aur deduplication me kya trade-off hai?**
*Answer:* `UNION` dono result sets combine karke global sort/hash distinct run karta hai taaki duplicate rows remove hon, jo large datasets par costly memory/CPU khaata hai. Agar dono queries logically disjoint hon ya duplicates allowed hon toh `UNION ALL` zero deduplication overhead ke saath seedha stream karta hai. **Follow-up:** Column types aur count dono sides par kaise hone chahiye? Exact matching column count aur compatible data types. `[tags: sql, optimization]`

**Q32. Soft deletes (`deleted_at IS NULL`) vs Hard deletes enterprise RAG aur audit systems me kya complexity laate hain?**
*Answer:* Soft delete compliance audit trail aur accidental deletion undo easily deta hai par har application query, unique constraint, aur vector/BM25 retrieval filter me `deleted_at IS NULL` check add karna padta hai. Hard/cryptographic delete GDPR erasure requests ke liye mandatory hai jahan backups/caches se bhi stale chunks purge hone chahiye. **Follow-up:** Unique email column soft delete ke saath kaise works? Partial unique index `CREATE UNIQUE INDEX ... ON users(email) WHERE deleted_at IS NULL`. `[tags: databases, design]`

---

## 3. FastAPI, Auth, Rate Limiting & API Operations (Q33–Q43)

**Q33. FastAPI me `@app.on_event("startup")` ki jagah `lifespan` async context manager kyun recommended hai?**
*Answer:* `on_event` startup aur shutdown handlers ko alag functions me tod kar shared resource cleanup aur error propagation brittle banata hai aur modern FastAPI me deprecated hai. `lifespan` `asynccontextmanager` `yield` se pehle HTTP pools, DB engines, aur tokenizers initialize karke `yield` ke baad deterministic `finally` cleanup guarantee karta hai. **Follow-up:** `TestClient(app)` bina `with TestClient(app) as client:` ke run ho toh kya hota hai? Lifespan startup/shutdown hooks execute hi nahi hote! `[tags: fastapi, architecture]`

**Q34. SSE (`Server-Sent Events`) vs WebSockets LLM token streaming me kab kaunsa better hai?**
*Answer:* Standard LLM chat responses unidirectional server-to-client token push karte hain, jahan plain HTTP/2 par SSE simple text frames, automatic client reconnect, aur standard proxies/load-balancers compatibility deta hai. WebSockets bidirectional full-duplex audio/voice barge-in streams (jahan client continuous mic frames + interrupt signals bhejta hai) ke liye superior hai. **Follow-up:** SSE response par kaunsa proxy header buffering band karta hai? `X-Accel-Buffering: no` aur `Cache-Control: no-cache`. `[tags: fastapi, streaming]`

**Q35. Fixed-Window vs Sliding-Window vs Token-Bucket rate limiting 429 burst spikes kaise handle karte hain?**
*Answer:* Fixed-window minute boundary par (`00:59` + `01:01`) 2x burst allow kar deta hai, jabki sliding-window log/counter pichhle exact `W` seconds track karke edge bursts eliminate karta hai. Token bucket controlled short bursts allow karte hue steady average refill rate enforce karta hai aur always `429` ke saath `Retry-After` header bhejna best practice hai. **Follow-up:** Distributed workers par sliding window atomic kaise rahega? Redis Lua script ya atomic ZSET cleanup+insert. `[tags: fastapi, reliability]`

**Q36. HTTP status codes `401`, `403`, `422`, `429` aur `503` API contracts me precisely kab return karte hain?**
*Answer:* `401 Unauthorized` missing ya invalid API key/JWT par, `403 Forbidden` authenticated identity ke unauthorized tenant/scope access par, aur `422 Unprocessable Content` schema/validation failure par return hota hai. `429` client quota exceed par `Retry-After` ke saath, aur `503` temporary upstream/readiness unavailability par clients ko backoff signal deta hai. **Follow-up:** Invalid tenant access par kabhi `404` kyun dete hain `403` ke bajay? Taaki attacker ko existence-of-resource ID enumerate karne ka oracle na mile. `[tags: fastapi, api]`

**Q37. Uvicorn workers vs Gunicorn + Uvicorn process model I/O aur CPU scaling kaise balance karta hai?**
*Answer:* Single Python process ek event loop ek CPU core par chalata hai; `uvicorn --workers N` ya multi-replica Kubernetes pods multi-core scale dete hain. Catch yeh hai ki process-local caches aur `InMemoryRateLimiter` workers ke beech share nahi hote — multi-worker deployments me rate limits, checkpoints, aur caches Redis/Postgres par shift karna zaroori hai. **Follow-up:** In-process worker count formula kya hota hai? FastAPI pure I/O services ke liye `1–2` workers per container pod (K8s horizontal scaling) predictable memory deta hai. `[tags: fastapi, deployment]`

**Q38. Graceful shutdown (`SIGTERM`) LLM streaming pods par dropped requests kaise bachata hai?**
*Answer:* Deploy/scale-down par pod ko `SIGTERM` milte hi readiness probe immediately fail karke load balancer se naya traffic lena band kar do, par in-flight SSE streams aur checkpoint writes finish karne ke liye `terminationGracePeriodSeconds` window do. Bina graceful draining ke users ko mid-sentence truncated responses aur half-written DB logs milte hain. **Follow-up:** Health `/healthz` aur Readiness `/readyz` endpoints alag kyun hone chahiye? Liveness process deadlock check karta hai; readiness DB/model warm-up pending hone par sirf LB routing pause karta hai. `[tags: devops, fastapi]`

**Q39. Cache Stampede (Thundering Herd) popular cached prompt expire hote hi upstream ko kaise crash kar sakta hai?**
*Answer:* Jab ek high-traffic key ka TTL exact time par expire hota hai toh hazaaron concurrent queries simultaneously cache miss dekh kar identical expensive LLM calls launch kar deti hain. Prevention ke liye per-key distributed mutex/singleflight coalescing, probabilistic early refresh, aur stale-while-revalidate patterns use hote hain. **Follow-up:** Chhote single-process async server me fast singleflight kaise likhte hain? Key par active `asyncio.Task` dict share karke same future await karo. `[tags: caching, reliability]`

**Q40. Request validation, Auth middleware, aur Rate limiting middleware kis exact order me execute hone chahiye?**
*Answer:* Sabse pehle `X-Request-ID` & panic-safe timing middleware wrap kare, phir authentication (`401`), phir per-tenant/IP rate limiting (`429`) taaki unauthorized ya abusive floods expensive body parsing aur downstream embedding calls na trigger karein. Uske baad Pydantic validation (`422`) aur route business logic execute ho. **Follow-up:** Rate limit ko Auth ke pehle kyun nahi lagate poori tarah? Unauthenticated IP limit DDoS shield deta hai par tenant-tier quotas sirf auth identity resolve hone ke baad lagte hain. `[tags: fastapi, security]`

**Q41. Background tasks (`FastAPI BackgroundTasks` vs Celery/ARQ/Redis queues) kab safe hain aur kab lost ho jaati hain?**
*Answer:* FastAPI `BackgroundTasks` same worker process me HTTP response send hone ke baad chhote telemetry writes ya lightweight hooks ke liye theek hai par process crash ya OOM par job silently mar jaati hai bina retry ke. Heavy PDF OCR, bulk ingestion, aur durable webhooks hamesha persistent queue (Redis/ARQ/Celery/SQS + DLQ) me jaane chahiye. **Follow-up:** Queue worker idempotent kaise rakhoge? Har job payload me `job_id` aur target `version_hash` check karke duplicate write ignore karo. `[tags: fastapi, architecture]`

**Q42. Structured JSON logging + error sanitization client security aur debugging dono kaise balance karta hai?**
*Answer:* Server logs me internal tracebacks, upstream URLs, `request_id`, aur latency buckets structured JSON fields me likho taaki log aggregators easily query karein, par HTTP response body me raw stack traces ya API headers kabhi expose mat karo. Client ko sirf safe error code + `request_id` do jisse support exact internal trace lookup kar sake. **Follow-up:** Header injection / log forging kaise rokte hain? User-supplied `X-Request-ID` ko strict length + `[a-zA-Z0-9_-]` regex se validate karke reject/regenerate karo. `[tags: production, security]`

**Q43. Contract testing OpenAPI schemas aur mock adapters ke through frontend-backend breakages kaise rokti hai?**
*Answer:* FastAPI automatically Pydantic models se versioned OpenAPI spec generate karta hai jisse TypeScript types aur response shape invariants CI me check kiye ja sakte hain. Mock adapters aur live clients same Pydantic response models share karein toh offline test pass hone par live payload schema surprise crash nahi hota. **Follow-up:** Live API response thoda extra field bheje toh Pydantic crash hona chahiye? `extra="ignore"` schema drift tolerate karta hai par missing required field explicit error raise karega. `[tags: fastapi, testing]`

---

## 4. Classical ML, Experimentation & System Design (Q44–Q60)

**Q44. Bias-Variance tradeoff aur RAG/ML models me underfitting vs overfitting signals kya hain?**
*Answer:* High bias (underfitting) tab hota hai jab simple model training aur validation dono par high error deta hai (missing features ya too-weak capacity). High variance (overfitting) training noise memorize karke train score great par unseen validation score poor deta hai; regularization, early stopping, cross-validation, aur diverse training data variance kam karte hain. **Follow-up:** Validation score training se better dikh raha hai — kya bug ho sakta hai? Train-val data leakage ya aggressive training dropout/augmentation! `[tags: machine-learning, fundamentals]`

**Q45. Class Imbalance (e.g., 1% fraud ya prompt injection) me Accuracy aur ROC-AUC kyun mislead karte hain aur kya use karein?**
*Answer:* 99% negative dataset me "predict always negative" model 99% accuracy aur misleadingly high ROC-AUC (true-negative dominance ki wajah se) dikha sakta hai. Imbalanced detection par **Precision-Recall AUC (`PR-AUC`)**, **F-beta score** (false-negative vs false-positive business cost ke hisaab se), aur calibration curves true minority-class performance dikhate hain. **Follow-up:** Threshold `0.5` change karne ka effect? Recall vs precision trade-off tune hota hai — PR curve par cost matrix se optimal threshold choose karo. `[tags: machine-learning, metrics]`

**Q46. Data Leakage ke 3 common sources aur time-series split me prevention kya hai?**
*Answer:* Sabse common bugs hain train+test split se **pehle** global `StandardScaler`/SMOTE fit karna, target information carry karne wale post-outcome columns include karna, aur time-series data par random shuffle split karna jisse future rows train set me aa jaati hain. Hamesha `Pipeline` transformers sirf training fold par fit karo aur temporal tasks par strict time-based split lagao. **Follow-up:** User-level grouped data me random split bug? Ek hi user ke rows train aur val dono me aakar identity memorize kar lenge — `GroupKFold` lagao. `[tags: machine-learning, evaluation]`

**Q47. L1 (Lasso) vs L2 (Ridge) regularization geometry aur feature selection me kaise alag hain?**
*Answer:* L1 loss weights ke absolute sum (`lambda * sum(|w|)`) ko penalize karta hai jiske diamond constraint corners sparse exact-zero weights produce karke implicit feature selection karte hain. L2 squared weights (`lambda * sum(w^2)`) ko smoothly shrink karta hai jisse correlated features ke beech weights evenly distribute hote hain aur numerical stability badhti hai. **Follow-up:** Collinear features par L1 aur L2 combine karne ke liye kya lagate hain? ElasticNet (`alpha * L1 + beta * L2`). `[tags: machine-learning, math]`

**Q48. Tabular business data par XGBoost / LightGBM aksar Neural Networks se better kyun perform karte hain?**
*Answer:* Decision-tree ensembles irregular decision boundaries, missing values, monotonic constraints, aur mixed categorical/numerical scales ko minimal feature scaling ke saath sample-efficiently capture karte hain. Deep networks tabular data par smooth hyperplanes aur heavy hyperparameter tuning maangte hain, jabki images, audio, aur unstructured text me neural embeddings clear winner hain. **Follow-up:** Tree models extrapolate kyun nahi kar paate range ke bahar? Leaf predictions training target values ke min/max range ke andar constant steps rehte hain. `[tags: machine-learning, models]`

**Q49. Data Drift vs Concept Drift production ML aur RAG monitoring me kaise detect aur handle hote hain?**
*Answer:* Data drift tab hota hai jab incoming feature/query distribution (`P(X)`) shift ho (e.g., naye domain queries aana), jise PSI, KS test, ya embedding centroid drift se bina ground-truth labels ke turant pakda jaata hai. Concept drift tab hai jab `P(Y|X)` relationship badal jaaye (same query ka valid answer badal gaya), jiske liye delayed human feedback, eval runs, aur periodic retraining chahiye. **Follow-up:** Embedding drift alert aate hi kya turant retrain karoge? Pehle slice inspect karo — naye seasonal topic ke liye sirf docs update kaafi ho sakta hai. `[tags: mlops, monitoring]`

**Q50. Online A/B Testing me Peeking Bias, Novelty Effect aur Sample Size planning kaise handle hote hain?**
*Answer:* Experiment chalte waqt roz p-value dekh kar pehli baar `< 0.05` dikhne par test stop karna false-positive rate dramatically inflate karta hai ("peeking"). Pre-experiment power analysis (baseline rate, MDE, power 0.8, alpha 0.05) se fixed horizon lock karo ya sequential testing/SPRT lagao, aur novelty decay dekhne ke liye kam se kam 1–2 full weekly cycles chalao. **Follow-up:** Variance kam karke experiment jaldi conclude kaise karein? Pre-experiment covariates use karke CUPED variance reduction lagao. `[tags: experimentation, statistics]`

**Q51. Simpson's Paradox AI model metrics aur search experiments ko kaise deceive karta hai?**
*Answer:* Jab confounded subgroups (e.g., Mobile vs Desktop traffic share, ya short vs long queries) ka mix variant A aur B me uneven ho toh overall aggregate metric Model A ko better dikha sakta hai jabki har individual subgroup me Model B jeet raha ho. Isliye har eval aur A/B dashboard ko query difficulty, language, aur device segments me stratify karke check karna zaroori hai. **Follow-up:** Fix kaise karte hain? Stratified randomization experiment assignment ke time aur subgroup-weighted metrics report karo. `[tags: statistics, evals]`

**Q52. Curse of Dimensionality high-dimensional embeddings aur distance search ko kaise impact karta hai?**
*Answer:* High dimensions me random points ke beech max aur min Euclidean distances ka ratio 1 ke paas collapse hone lagta hai jisse raw distance discrimination blur hota hai aur exact k-NN O(N*d) scan slow ho jaata hai. Iska solution hai unit normalization + cosine similarity, compact dense representations (Matryoshka truncation), aur graph/cluster ANN indexes (`HNSW`, `IVF-PQ`). **Follow-up:** Matryoshka embeddings kaise helpful hain? Ek model se 1024-dim ke bajay front 256 dims slice karke 4x kam storage me 95%+ recall mil jaata hai. `[tags: machine-learning, embeddings]`

**Q53. Training-Serving Skew kya hai aur offline high metric model production me kyun fail hota hai?**
*Answer:* Jab offline training notebook ek pipeline/tokenizer/null-handler use kare aur real-time inference API thode alag SQL logic, feature scaling, ya chunk normalization se inputs banaye toh silent prediction drift aata hai. Shared versioned feature transforms, frozen tokenizer/normalization artifacts, aur shadow request-replay parity checks is skew ko roktein hain. **Follow-up:** Feature Store kab is problem ko justify karta hai? Jab multiple teams aur online low-latency + offline batch training same point-in-time features share karein. `[tags: mlops, architecture]`

**Q54. Two-Stage Retrieval + Reranking architecture large recommendation aur RAG systems me kyun standard hai?**
*Answer:* Million items par heavy cross-feature ya cross-encoder model run karna latency budget (>50ms) me impossible hota hai. Stage 1 fast candidate generators (BM25 + HNSW ANN + business rules) milliseconds me top 100–500 candidates laate hain, aur Stage 2 feature-rich ranker/cross-encoder un candidates ko final top-10 precision ke liye score karta hai. **Follow-up:** Stage 1 bottleneck kaise identify karoge? Recall@500 measure karke dekho kya true winners candidate set me pahunch bhi rahe hain. `[tags: system-design, search]`

**Q55. Back-of-the-envelope capacity math: 500 DAU vs 100K DAU RAG system ke QPS aur vector RAM kaise estimate karte hain?**
*Answer:* Daily queries ko `86,400` seconds se divide karke avg QPS nikalo aur `3x–5x` peak multiplier lagao (e.g., 1M queries/day ~= 12 avg QPS, ~40–60 peak QPS). Vector RAM ke liye `num_chunks * dims * 4 bytes` (float32) plus ~1.3–1.5x HNSW graph overhead multiply karke decide hota hai single node RAM kaafi hai ya PQ quantization/sharding chahiye. **Follow-up:** Token cost estimation ka quickest rule? `(avg_input_tokens * price_in + avg_output_tokens * price_out) * monthly_queries`, cache hit rate subtract karke. `[tags: system-design, math]`

**Q56. Multi-tenant AI queues me "Noisy Neighbor" problem kya hai aur isolation kaise enforce hota hai?**
*Answer:* Agar saare tenants ek single shared FIFO ingestion ya inference queue share karein toh ek tenant ka 10,000-PDF bulk upload baaki tenants ke interactive chat/ingestion jobs ko hours tak block kar dega. Fair scheduling (per-tenant concurrency caps, token-bucket rate limits, interactive vs batch separate worker pools) se ek tenant ki burst sirf usi par throttle hoti hai. **Follow-up:** Enterprise paying tenants ko SLA guarantee kaise milega? Tiered priority queues + dedicated burst headroom. `[tags: system-design, multitenancy]`

**Q57. Shadow Deployment vs Canary Deployment new model ya prompt pipeline rollout me kab kaunsa choose karein?**
*Answer:* Shadow deployment live traffic asynchronously copy karke naye candidate par chalata hai aur response user ko dikhaye bina logs/evals compare karta hai (zero user blast radius, 2x inference cost). Canary real traffic ke 1–5% users ko naya response serve karke live UX latency/feedback verify karta hai auto-rollback guards ke saath. **Follow-up:** Mutating side-effect tools shadow mode me kyun nahi chalane chahiye? Shadow requests duplicate emails ya DB writes trigger kar dengi — read/dry-run mock tools par limit rakho. `[tags: system-design, devops]`

**Q58. Precision-Recall tradeoff search/RAG refusal thresholds aur spam filters me kaise calibrate karte hain?**
*Answer:* Refusal threshold bahut strict (high precision, low recall) rakhne par valid user queries bhi "Sorry, I don't know" reject hone lagti hain; bahut loose (high recall, low precision) rakhne par irrelevant chunks LLM hallucination badhate hain. Golden labeled dataset par false-refusal rate vs hallucination rate plot karke business risk ke hisaab se threshold select karo. **Follow-up:** High-stakes medical/legal bot kis side bias karega? High precision + safe human escalation (false answer se safe refusal much better hai). `[tags: evaluation, ml]`

**Q59. Cold-Start problem recommendation ya brand-new workspace RAG me kaise mitigate karte hain?**
*Answer:* Naye user ya newly onboarded workspace ke paas historical interaction data nahi hota, isliye collaborative filtering ya personalized re-ranking weak rehti hai. Solution hai fallback hybrid strategy: onboarding metadata, content-based embeddings/BM25 lexical baselines, global popular FAQs, aur zero-interaction prompt templates jab tak behavioral signals accumulate na hon. **Follow-up:** RAG me brand-new empty workspace par UI crash/bad LLM answer kaise bachega? Explicit empty-index guard jo friendly onboarding upload prompt return kare. `[tags: system-design, ml]`

**Q60. Calibration (Platt Scaling / Isotonic Regression / Temperature Scaling) classifier probabilities ke liye kab zaroori hai?**
*Answer:* Kai models (SVM, boosted trees, ya heavily imbalanced classifiers) ranking sahi rakhte hain par unki raw `predict_proba()` values true empirical probability match nahi karti (overconfident `0.99` when actual positive rate `0.60`). Agar probability expected-value cost decisions ya model routing thresholds me directly use ho rahi hai toh validation fold par Temperature/Isotonic calibration lagana mandatory hai. **Follow-up:** Calibration measure kis metric se hota hai? Brier Score aur Expected Calibration Error (ECE) reliability diagrams se. `[tags: machine-learning, metrics]`
