---
title: Async & Concurrency
colab: notebooks/02_python_async.ipynb
---

# Async & Concurrency — asyncio, Threads, GIL aur LLM Concurrency

## 1. Introduction

Ek LLM call 2–5 seconds leti hai. 50 documents summarise karne hain? Sequential = 150+
seconds. Concurrency se: 10–20 seconds. Yeh chapter tumhe sikhata hai **kaise parallelise
karna** — aur equally important — **kab kya use karna**: async, threads, ya processes.
GIL ko bhi samajh lenge, kyunki interview me pakka aata hai.

## 2. Why does this exist?

Tumhara RAG app 100 users ko serve karti hai. Har request me: embedding call (200ms), vector
search (50ms), LLM call (3s). **Agar sab sequential hota** — server ek waqt me 1 request
handle karta, baaki 99 users queue me stare karte. Concurrency ka poora point: **waits ko
overlap karna**, taaki ek worker I/O ka intezaar karte-karte doosre kaam kar sake.

## 3. Learning objectives

- Synchronous vs asynchronous execution ka mental model
- `async`/`await` syntax, asyncio coroutines, tasks, gather
- Threads, multiprocessing, concurrent.futures
- GIL — kya hai, kaunsa workload affected hai
- I/O-bound vs CPU-bound decision framework
- Practical: concurrent LLM calls with rate limiting

## 4. Prerequisites

[Advanced Python](advanced-python.md) — generators aur context managers.

## 5. Conceptual explanation

### Do problems, teeno solutions

Concurrency ke do alag problems hain, aur unke alag solutions:

1. **I/O-bound** (network calls, disk, DB): CPU idle baitha wait karta hai. Solution:
   overlapping waits — `asyncio` ya threads.
2. **CPU-bound** (embeddings compute, image processing): CPU hi bottleneck. Solution:
   **multiple processes** (ya native libraries jo GIL release karti hain — numpy!).

```mermaid
flowchart TD
    Q{"Bottleneck kya hai?"} -->|"network/disk wait"| IO["I/O-bound"]
    Q -->|"CPU computation"| CPU["CPU-bound"]
    IO -->|"HTTP calls, FastAPI default"| A["asyncio<br/>(async/await)"]
    IO -->|"legacy sync libs"| T["ThreadPoolExecutor"]
    CPU -->|"pure Python compute"| P["ProcessPoolExecutor"]
    CPU -->|"numpy / ML libs (GIL released)"| N["Direct calls — already parallel"]
```

**Diagram kya batata hai:** solution selection ka decision tree. 90% AI Engineering
workload I/O-bound hai (LLM APIs, vector DBs) — isliye async is book ka default pattern hai.

### asyncio — cooperative concurrency

`async def` se **coroutine** banta hai. `await` bolta hai: "yahan I/O wait hai — event loop
ko control do, doosra kaam karo."

```python
import asyncio

async def call_llm(session, model: str, prompt: str) -> str:
    print(f"start: {prompt[:20]}")
    await asyncio.sleep(2)          # yahan "network wait" hota hai (demo)
    print(f"done : {prompt[:20]}")
    return f"answer for {prompt[:20]}"

async def main():
    results = await asyncio.gather(
        call_llm(None, "m1", "first prompt"),
        call_llm(None, "m2", "second prompt"),
        call_llm(None, "m3", "third prompt"),
    )
    print(f"total: {len(results)} answers")   # 3 answers, ~2s total (not 6s!)

asyncio.run(main())
```

Key concepts:

- **Event loop** = scheduler jo ready coroutines chalata hai; `await` par switch.
- **Tasks** = scheduled coroutines: `t = asyncio.create_task(call_llm(...))`.
- **gather(...)** = multiple coroutines concurrently, results order preserved.
- **Timeouts:** `async with asyncio.timeout(10):` (3.11+) ya `asyncio.wait_for(coro, timeout=10)`.
- **Cancellation** cooperative hai — coroutine `await` points par CancelledError receive karti hai.

**Rule #1:** `await` ke bina async function koi concurrency nahi deta — sirf ek coroutine
object ban jaata hai jo execute nahi hua. Calling `call_llm(...)` directly = nothing happens.

### Threads — OS-level concurrency

Thread = OS-managed execution lane. Python me `threading` ya high-level
`concurrent.futures.ThreadPoolExecutor`:

```python
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
import urllib.request

def fetch(url: str) -> int:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return len(resp.read())

urls = ["https://httpbin.org/get"] * 5

start = perf_counter()
with ThreadPoolExecutor(max_workers=5) as pool:
    sizes = list(pool.map(fetch, urls))
print(f"parallel: {perf_counter() - start:.1f}s")     # ~0.5s
```

Threads use karo jab: library async support nahi karti (`requests`), ya callback-style
simplicity chahiye. Har thread ~8MB stack memory leta hai — 1000 threads heavy hain;
asyncio me 10,000 connections cheap hain.

### Multiprocessing aur GIL

**GIL (Global Interpreter Lock):** CPython me ek waqt me **sirf ek thread Python bytecode
execute kar sakta hai**. Isliye threads se CPU-bound speedup nahi milta — I/O-bound me
haan (wait ke waqt GIL release hota hai).

```python
from concurrent.futures import ProcessPoolExecutor

def cpu_work(n: int) -> int:
    return sum(i * i for i in range(n))

if __name__ == "__main__":                       # Windows/multiprocessing me REQUIRED
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(cpu_work, [10_000_000] * 4))
```

Processes apna Python interpreter + memory laate hain — GIL bypass. Tradeoff: startup cost
+ data pickling between processes. Practical AI note: `numpy`/`torch` operations C-level
par hain aur GIL release karte hain — CPU-bound maths in libraries me threads se bhi
parallel ho jaata hai.

### I/O-bound vs CPU-bound — decision framework

| Workload | Example | Best tool |
|---|---|---|
| I/O-bound, async lib available | httpx LLM calls | asyncio |
| I/O-bound, sync-only lib | `requests`, boto3 | ThreadPoolExecutor |
| CPU-bound, pure Python | parsing, custom compute | ProcessPoolExecutor |
| CPU-bound, native libs | embeddings via numpy/torch | direct (GIL released) |
| Mixed app | FastAPI service | async endpoints + threadpool for sync deps |

### Practical pattern — concurrent LLM calls with rate limiting

```python
import asyncio

async def bounded_call(sem: asyncio.Semaphore, fn, *args, **kwargs):
    async with sem:                     # max N concurrent calls
        return await fn(*args, **kwargs)

async def summarise_all(documents, call_fn, max_concurrency=5):
    sem = asyncio.Semaphore(max_concurrency)
    tasks = [bounded_call(sem, call_fn, doc) for doc in documents]
    return await asyncio.gather(*tasks, return_exceptions=True)
   # return_exceptions=True: ek failure sabko nahi giraata — results me exception aata hai
```

`return_exceptions=True` production me important hai: partial success handle karna
(kaise [reliability chapter](../production-ai/reliability-observability.md) me detail hai).

## 6. Internal working

- asyncio: single-threaded event loop; coroutines objects with suspension points; I/O
  event notifications (epoll/kqueue) par non-blocking sockets.
- Threads: OS scheduler preemptive; Python me GIL sirf bytecode execution serialize karta
  hai; blocking C calls (HTTP socket wait) GIL release karti hain — isliye I/O threads kaam
  karte hain.
- Processes: fork/spawn; IPC via pickle/queues; memory overhead alag-alag interpreter.

## 7. Visual explanation

Upar do diagrams hain: decision tree (selection) aur — conceptual timing comparison:

```text
Sequential:  [LLM call 1 ████ 2s][call 2 ████ 2s][call 3 ████ 2s]  = 6s
Concurrent:  [call 1 ████ 2s]
             [call 2 ████ 2s]
             [call 3 ████ 2s]                                      = 2s
```

**Waits overlap ho rahe hain** — CPU busy nahi hota, bas blocking nahi hoti. Yehi async
ka business value hai.

## 8. Code demonstration — complete runnable async example

```python
# async_demo.py — timing comparison: sequential vs concurrent (no external deps)
import asyncio
from time import perf_counter

async def fake_llm_call(name: str, seconds: float = 1.0) -> str:
    await asyncio.sleep(seconds)              # I/O wait simulate
    return f"{name} done"

async def run_sequential():
    results = []
    for i in range(3):
        results.append(await fake_llm_call(f"task-{i}"))
    return results

async def run_concurrent():
    return await asyncio.gather(*[fake_llm_call(f"task-{i}") for i in range(3)])

async def main():
    t0 = perf_counter()
    await run_sequential()
    t1 = perf_counter()
    await run_concurrent()
    t2 = perf_counter()
    print(f"sequential: {t1 - t0:.2f}s | concurrent: {t2 - t1:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
```

## 9. Line-by-line explanation

- `async def fake_llm_call` — coroutine; `await asyncio.sleep` = non-blocking wait (real
  code me yeh httpx request hota hai).
- `asyncio.gather(*[...])` — list comprehension se tasks + gather; results order input
  order me hi aata hai (mapping easy).
- `asyncio.run(main())` — event loop create + run + cleanup; script entry point me ek baar.
- No `await` anywhere → no concurrency — common bug: `gather([coro() for ...])` me list
  comprehension ka hona zaroori hai, direct call nahi.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    python async_demo.py
    ```

=== "Linux / Bash"

    ```bash
    python3 async_demo.py
    ```

## 11. Expected output

```text
sequential: 3.00s | concurrent: 1.00s
```

Exact numbers machine-dependent, but ratio ~3:1 clearly dikhega.

## 12. Practical application

- **FastAPI:** `async def` endpoints LLM/vector-DB calls ko overlap karte hain — ek worker
  se hundreds of concurrent requests.
- **Batch processing:** 500 documents embed karna — semaphore-bounded gather.
- **Agent workflows:** parallel tool calls (web search + DB query) async me natural.
- **Data pipelines:** ingestion (parse → chunk → embed) pipeline stages overlap.

## 13. Common mistakes

- **`await` bhool jaana** — coroutine object bana, kabhi execute nahi hua; warning aati hai
  (`coroutine ... was never awaited`).
- **Blocking call inside async function** — `time.sleep()` ya sync `requests` call event
  loop ko freeze kar deta hai (poore server ki latency sad). Use async libs (httpx,
  asyncpg) ya `asyncio.to_thread()`.
- **gather me exceptions ignore** — `return_exceptions=True` ke bina pehla exception sab
  tasks cancel karta hai.
- **Unbounded concurrency** — 10,000 requests ek saath = provider rate-limit + own server
  meltdown; semaphore hamesha.
- **GIL misunderstanding** — "threads se speedup nahi milega" sirf CPU-bound pure-Python ke
  liye sach hai; I/O me threads bhi kaam karte hain.

## 14. Performance aur security

- **Performance:** max_workers / semaphore tuning = provider rate limit × safety margin;
  connection pooling (httpx AsyncClient reuse); streaming responses memory flat rakhte hain.
- **Security:** async code me request context variables (user identity) har task me propagate
  karna sochna — contextvars module. Race conditions shared state par (e.g., counter increments)
  — locks ya single-writer pattern.

## 15. Exercises

1. `async_demo.py` chalao; 10 tasks pe extend karo aur sequential/concurrent ratio note karo.
2. Semaphore exercise: `max_concurrency=2` laga ke 8 fake tasks ki timing dekho (expected:
   ~4 batches × 1s ≈ 4s).
3. ThreadPoolExecutor se `httpbin.org/get` 5 URLs parallel fetch karo; asyncio + httpx
   version se compare karo.
4. Ek CPU-bound function (pure Python sum) ko threads vs processes pe benchmark karo —
   GIL effect dekho.

**Answers (verification):** 2 — total time ≈ ceil(8/2) × 1s = 4s. 4 — threads ≈ sequential
(same total), processes ≈ N× speedup (cores ke hisaab se). Yeh GIL ka live proof hai.

## 16. Interview Questions

**Q1. GIL kya hai aur kab matter karta hai?**
*Answer:* CPython ka global lock — ek waqt me ek thread bytecode execute kar sake. CPU-bound
pure-Python work me threads se speedup nahi milta (GIL ko processes/numpy jaisi GIL-releasing
libs chahiye). I/O-bound me GIL release hota hai wait ke time — threads kaam karte hain.

**Q2. asyncio kaise kaam karta hai?**
*Answer:* Single-threaded event loop cooperative concurrency chalata hai; coroutines `await`
par control loop ko dete hain; loop ready I/O events par coroutines resume karta hai. Blocking
call loop freeze karta hai — async libs ya `to_thread` use karo.

**Q3. 5000 LLM calls karna hai, rate limit 10/sec — design?**
*Answer:* Semaphore(10) + gather, per-call retry with backoff on 429 (Retry-After respect),
partial-failure handling (return_exceptions), progress tracking, aur batching if provider
supports batch API. Cost + latency budget bhi compute karo.

**Q4. FastAPI me `def` vs `async def` endpoint me difference?**
*Answer:* `async def` → event loop par directly; blocking calls yahan loop freeze karte
hain. `def` → threadpool me chalta hai (sync libs ke liye safe). Rule: async libs use karo
to `async def`, warna `def`.

## 17. Quick Revision

- I/O-bound → async (ya threads); CPU-bound pure Python → processes; native libs → direct.
- `await` = suspension point; gather = concurrent fan-out; Semaphore = bounded concurrency.
- GIL: threads ≠ CPU parallelism in Python; I/O ke waqt release hota hai.
- `return_exceptions=True` + retries + timeouts = production-grade async LLM calls.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Async & Concurrency">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "100 concurrent LLM API calls ko rate-limit safe tarike se bound karne ka Python asyncio primitive kaunsa hai?",
        "options": ["asyncio.Semaphore", "time.sleep()", "Global Interpreter Lock"],
        "answer": 0,
        "explain": "asyncio.Semaphore(N) ek saath max N coroutines ko active rakhta hai taaki upstream rate limits na tootein."
      },
      {
        "q": "CPU-bound pure Python loops parallelise karne ke liye kya use karna chahiye?",
        "options": ["multiprocessing / ProcessPoolExecutor", "asyncio.gather()", "Single thread loop"],
        "answer": 0,
        "explain": "Python ka GIL ek process me ek waqt me ek Python bytecode thread chalata hai; CPU-bound work ke liye processes chahiye."
      }
    ]
  }
  </script>
</div>

- [FastAPI Foundations](../fastapi/fastapi-foundations.md) — async endpoints in practice
- [Reliability & Observability](../production-ai/reliability-observability.md) — retry/backoff patterns
- [LLM API Fundamentals](../generative-ai/llm-api-fundamentals.md) — streaming + concurrency combo

## 19. References

- asyncio — [docs.python.org/3/library/asyncio.html](https://docs.python.org/3/library/asyncio.html) (verified 2026-12-18)
- concurrent.futures — [docs.python.org/3/library/concurrent.futures.html](https://docs.python.org/3/library/concurrent.futures.html) (verified 2026-12-18)
- GIL (Python FAQ) — [docs.python.org/3/faq/library.html#can-t-we-get-rid-of-the-global-interpreter-lock](https://docs.python.org/3/faq/library.html) (verified 2026-12-18)
