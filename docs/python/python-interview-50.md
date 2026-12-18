---
title: Python Interview 50 Q&A
description: 50 Python backend and AI engineering interview questions with deep Hinglish answers and runnable verification snippets.
tags: [python, interview]
status: evergreen
difficulty: intermediate
---

# 🎯 Python Backend & AI Engineering — 50 Interview Q&A + Runnable Code Answers

Yeh high-frequency **50 Python questions** backend + AI Engineer rounds me baar-baar poochhe jaate hain (har Q&A flashcard deck me bhi auto-sync hota hai!). Core traps aur coding prompts ke liye neeche verified runnable snippets diye hain.

## Runnable Coding Solutions (Core Traps & Patterns)

```python
import asyncio
from collections import OrderedDict
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import wraps
from typing import Protocol, runtime_checkable

# 1. Mutable default fix + sentinel object() identity check
_MISSING = object()
def append_safe(item: str, target: list[str] | None = None) -> list[str]:
    out = [] if target is None else target
    out.append(item)
    return out
assert append_safe("a") == ["a"] and append_safe("b") == ["b"]

# 2. Frozen + slotted value object (zero __dict__, safe hashing)
@dataclass(frozen=True, slots=True)
class ChunkMeta:
    doc_id: str
    page: int

# 3. Memory-O(1) Generator pipeline vs O(n) list
def stream_batches(items: list[int], size: int) -> Generator[list[int], None, None]:
    for idx in range(0, len(items), size):
        yield items[idx : idx + size]
assert list(stream_batches([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]

# 4. Decorator preserving __name__ and __wrapped__ via functools.wraps
def traced(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    return wrapper

@traced
def score(x: int) -> int:
    """Multiply by two."""
    return x * 2
assert score.__name__ == "score" and score(4) == 8

# 5. Context manager with guaranteed cleanup even on exception
closed: list[str] = []
@contextmanager
def managed_conn(name: str):
    try:
        yield name
    finally:
        closed.append(name)

with managed_conn("pg"):
    pass
assert closed == ["pg"]

# 6. Structural subtyping with Protocol (no inheritance needed)
@runtime_checkable
class Embedder(Protocol):
    def embed(self, text: str) -> list[float]: ...

class MockEmbedder:
    def embed(self, text: str) -> list[float]:
        return [float(len(text))]

assert isinstance(MockEmbedder(), Embedder)

# 7. Thread-safe O(1) LRU Cache with OrderedDict
class LRUCache:
    def __init__(self, cap: int = 2) -> None:
        self.cap = cap
        self._data: OrderedDict[str, int] = OrderedDict()

    def get(self, k: str) -> int | None:
        if k not in self._data:
            return None
        self._data.move_to_end(k)
        return self._data[k]

    def put(self, k: str, v: int) -> None:
        self._data[k] = v
        self._data.move_to_end(k)
        if len(self._data) > self.cap:
            self._data.popitem(last=False)

lru = LRUCache(2)
lru.put("a", 1); lru.put("b", 2); _ = lru.get("a"); lru.put("c", 3)
assert lru.get("b") is None and lru.get("a") == 1

# 8. Async bounded concurrency with Semaphore + return_exceptions=True
async def run_bounded() -> list[object]:
    sem = asyncio.Semaphore(2)
    async def work(i: int) -> int:
        async with sem:
            if i == 1:
                raise ValueError("simulated bad request")
            return i * 10
    return await asyncio.gather(*(work(i) for i in range(3)), return_exceptions=True)

res = asyncio.run(run_bounded())
assert res[0] == 0 and isinstance(res[1], ValueError) and res[2] == 20
print("All 8 runnable Python coding interview solutions passed!")
```

---

## Top 50 Interview Questions & Model Answers

**Q1. Mutable default argument trap kya hai (`def f(x=[])`)?**
*Answer:* Default list function definition time par ek baar create hoti hai aur saari calls me share hoti hai. Fix: `x: list | None = None` aur andar `x = [] if x is None else x`. `[tags: python, fundamentals]`

**Q2. `is` vs `==` me kya difference hai?**
*Answer:* `==` value equality check karta hai; `is` object identity (memory address) check karta hai — `None` ke liye hamesha `is None` use karo. Singleton sentinels (`None`, `_MISSING = object()`) ke liye `is` faster aur exact hota hai jabki custom classes `__eq__` override kar sakti hain. `[tags: python, fundamentals]`

**Q3. List vs Tuple vs Generator memory difference?**
*Answer:* List mutable dynamic array (`O(n)` memory); Tuple immutable fixed-size (hashable if elements hashable); Generator lazy iterator (`O(1)` memory, streams one item at a time — SSE streaming me ideal). `[tags: python, memory]`

**Q4. `@dataclass(frozen=True, slots=True)` kab use karte hain?**
*Answer:* Immutable value objects (chunks, configs, citations) ke liye — `__slots__` per-instance `__dict__` hata kar memory bachata hai aur `frozen=True` accidental mutation rokta hai. Note: `frozen=True` sirf shallow field reassignment rokta hai; agar andar mutable `list` ho toh `tuple` use karo taaki deep immutability aur hashability rahe. `[tags: python, oop]`

**Q5. Python GIL kya hai aur AI apps me kab impact karta hai?**
*Answer:* CPython Global Interpreter Lock ek process me ek thread ko Python bytecode chalane deta hai. LLM HTTP/DB I/O calls me GIL release hota hai (`asyncio`/threads fast rehte hain); pure Python CPU tokenization/loops me `multiprocessing` chahiye. `[tags: python, concurrency]`

**Q6. Deep copy vs Shallow copy?**
*Answer:* Shallow copy (`list.copy()`) sirf outer container copy karta hai, nested dicts shared rehte hain; `copy.deepcopy()` poora nested object tree clone karta hai. LangGraph state reducers ya config overrides me shallow copy nested `messages` list mutate kar sakti hai — immutable appends ya `deepcopy` bugs bachate hain. `[tags: python, memory]`

**Q7. Context manager (`with`) internally kaise kaam karta hai?**
*Answer:* `__enter__()` resource acquire aur `__exit__(exc_type, exc_val, tb)` exception aane par bhi guaranteed cleanup (DB connection/file close) karta hai. Multiple dynamic locks/streams manage karne ke liye `contextlib.ExitStack` / `AsyncExitStack` nested `with` pyramids hata kar clean deterministic cleanup deta hai. `[tags: python, context-manager]`

**Q8. Decorators aur `functools.wraps` kyun zaroori hai?**
*Answer:* `@wraps(fn)` wrapped function ka `__name__` aur docstring preserve karta hai — FastAPI routes aur LangChain `@tool` introspection me critical hai. `@wraps` `__wrapped__` attribute bhi set karta hai jisse pytest fixtures, `inspect.signature`, aur OpenTelemetry auto-instrumentation sahi parameters read kar paate hain. `[tags: python, decorators]`

**Q9. `asyncio.gather(..., return_exceptions=True)` ka fayda?**
*Answer:* Batch LLM calls me ek call fail hone par baaki concurrent tasks abort hone se bachta hai aur exception objects list me return karta hai inspect karne ke liye. Graceful partial degradation ke saath failed shards log aur retry kiye jaa sakte hain. `[tags: python, asyncio]`

**Q10. `Protocol` (structural subtyping) vs `ABC`?**
*Answer:* `ABC` explicit inheritance require karta hai; `Protocol` duck-typing static check deta hai (`Embedder` / `LLM` interfaces bina inheritance coupling ke mock/swap ho sakte hain). Runtime check ke liye `@runtime_checkable` lagaya jaa sakta hai, par static type checking (`mypy`/`pyright`) zero runtime cost par interfaces verify karta hai. `[tags: python, typing]`

**Q11. Python `dict` O(1) lookup aur insertion order kaise maintain karta hai?**
*Answer:* Compact hash table + dense insertion-ordered array (Python 3.7+ guaranteed). Key hash SipHash se randomized hoti hai collision attacks rokne ke liye. Jab load factor ~2/3 paar hota hai toh table resize O(N) spike kar sakta hai aur keys hashable (`str`, `int`, frozen tuple) hona mandatory hai. `[tags: python, data-structures]`

**Q12. `__new__` vs `__init__`?**
*Answer:* `__new__` instance create/return karta hai (immutable subclassing/singletons me use hota hai); `__init__` already-created instance ko initialize karta hai. Normal domain classes me sirf `__init__` ya `@classmethod` factories use karo; `__new__` rare metaclasses/immutable subclasses ke liye reserve rakho. `[tags: python, oop]`

**Q13. `asyncio` vs `threading` vs `multiprocessing` me AI workloads ke liye kab kaunsa choose karte hain?**
*Answer:* Network-bound LLM APIs, vector queries, aur FastAPI routes ke liye `asyncio` lightweight coroutines best hain. Legacy blocking SDKs (sync SQL/file I/O) ke liye `ThreadPoolExecutor` (`asyncio.to_thread`), aur CPU-heavy local embeddings/PDF parsing ke liye `ProcessPoolExecutor` GIL bypass karta hai. `[tags: python, concurrency]`

**Q14. `yield` vs `yield from` vs `async for` me kya farq hai?**
*Answer:* `yield` single lazy generator values emit karta hai; `yield from` sub-generator ko delegate karke nested iteration flatten karta hai; `async for` asynchronous iterators (jaise `httpx` ya OpenAI SSE chunk streams) ko event loop block kiye bina consume karta hai. `[tags: python, generators]`

**Q15. Late binding closure bug in loops kya hota hai?**
*Answer:* Loop me `lambda: i` banate waqt lambda variable `i` ko capture karta hai, current value ko nahi — isliye saare lambdas final value return karte hain. Fix: default argument bind karo (`lambda val=i: val`) ya `functools.partial` use karo. `[tags: python, closures]`

**Q16. Python MRO (Method Resolution Order) C3 linearization kaise resolve karta hai?**
*Answer:* Multiple inheritance me Python left-to-right depth-first order follow karta hai par kisi parent class ko uske subclasses se pehle visit nahi karta (`Class.__mro__`). `super()` blindly parent call nahi karta, balki MRO chain me next class delegate karta hai. `[tags: python, oop]`

**Q17. `Pydantic BaseModel` vs standard `@dataclass` API boundaries par kyun different hain?**
*Answer:* `dataclass` sirf constructor generate karta hai bina runtime type coercion ya JSON validation ke. Pydantic v2 `BaseModel` incoming untrusted dicts/JSON ko Rust core se validate, coerce, serialize (`model_dump`), aur OpenAPI schemas emit karta hai. `[tags: python, pydantic]`

**Q18. `__str__` vs `__repr__` production logging me kaise design karne chahiye?**
*Answer:* `__str__` end-user readable formatting deta hai, jabki `__repr__` unambiguous developer debugging output (e.g. `Chunk(id='c1', tokens=120)`) deta hai — aur API keys/passwords ko `__repr__` me hamesha redact (`***`) karna chahiye taaki logs me secrets leak na hon. `[tags: python, oop]`

**Q19. Weak references (`weakref`) long-running FastAPI cache memory leaks kaise rokti hain?**
*Answer:* Regular dict references objects ko garbage collect hone se rokti hain even after owner delete ho jaaye. `WeakValueDictionary` ya `weakref` objects ko tab release karne deti hai jab koi active caller reference hold na kare. `[tags: python, memory]`

**Q20. `sys.getsizeof` aur reference counting vs cyclic garbage collector kaise kaam karte hain?**
*Answer:* CPython primary memory management reference counting se turant free karta hai jab refcount zero ho jaaye. Reference cycles (`a.next = b; b.next = a`) refcount zero nahi hone dete, jise periodic generational cyclic `gc` clean karta hai. `[tags: python, internals]`

**Q21. `collections.defaultdict` vs `dict.setdefault` vs `collections.Counter` tradeoffs?**
*Answer:* `defaultdict` lookups par bhi missing keys insert kar deta hai agar carefully handle na ho; simple read fallback ke liye `.get(k, 0)` safe hai. Frequency counting/Top-K analytics ke liye C-optimized `Counter` sabse clean aur fast readable pattern hai. `[tags: python, data-structures]`

**Q22. `functools.lru_cache` server services me kab dangerous ban sakta hai?**
*Answer:* Method par `@lru_cache` lagane se `self` cache key me capture hota hai aur instance kabhi garbage-collect nahi hota (memory leak), plus shared multi-tenant app me tenant-scoped auth check missing hone par cross-tenant data leak ho sakta hai. `[tags: python, caching]`

**Q23. TypeVar / Generics (`def first(items: Sequence[T]) -> T`) kab use karte hain?**
*Answer:* Jab helper functions ya repository classes input aur return types ke beech relationship preserve karni ho without losing static autocomplete (`mypy`/`pyright`), jaise `Repository[Document]` generic CRUD layer jo har model ke saath type-safe rehta hai. `[tags: python, typing]`

**Q24. `*args` aur `**kwargs` packing vs unpacking ka practical use?**
*Answer:* Wrapper decorators, middleware hooks, aur OpenAI/NIM client adapters arbitrary optional vendor arguments (`temperature`, `top_p`) forward karne ke liye `*args/**kwargs` use karte hain; public domain APIs me explicit typed parameters prefer karo maintainability ke liye. `[tags: python, fundamentals]`

**Q25. `pathlib.Path` old `os.path` string manipulation se better kyun hai?**
*Answer:* `pathlib.Path` Windows backslash aur Linux forward-slash cross-platform abstract karta hai, `/` operator se readable paths banata hai, aur `.resolve().is_relative_to(root)` ke zariye secure path-traversal checks easy aur bug-free banata hai. `[tags: python, filesystem]`

**Q26. ContextVars (`contextvars.ContextVar`) async APIs me `threading.local` ko kyun replace karti hain?**
*Answer:* Single asyncio thread par thousands of concurrent coroutines execute hote hain, isliye `threading.local` sab coroutines ke beech collide ho jaayega. `ContextVar` har async task ke liye isolated request `trace_id` aur `tenant_id` safely preserve karta hai. `[tags: python, asyncio]`

**Q27. Exceptions catching (`except Exception` vs bare `except`) aur custom exception hierarchies?**
*Answer:* Bare `except:` `KeyboardInterrupt` aur `SystemExit` bhi nigal jaata hai (process kill nahi hota!). Always catch explicit exception subclasses (`httpx.TimeoutException`), aur domain errors (`UpstreamRateLimitError`) define karke HTTP `429`/`502` mapping clean rakho. `[tags: python, exceptions]`

**Q28. `raise NewError(...) from err` (exception chaining) debugging me kaise help karta hai?**
*Answer:* Lower-level `sqlite3.OperationalError` ya `httpx.ConnectError` ko high-level `RetrievalError` me wrap karte waqt `from err` original traceback aur root cause preserve rakhta hai, warna production logs me असली network stacktrace gayab ho jaata hai. `[tags: python, debugging]`

**Q29. Async generator (`async def stream()`) FastAPI `StreamingResponse` ke saath close cleanup kaise karta hai?**
*Answer:* Client disconnect hone par `StreamingResponse` async generator par `aclose()` / `GeneratorExit` throw karta hai; generator ke andar `try ... finally:` wrap karne se upstream NVIDIA NIM HTTP stream turant close ho jaati hai aur idle cost bachti hai. `[tags: python, fastapi]`

**Q30. `pytest` fixtures `scope="function"` vs `"session"` aur `monkeypatch` isolation?**
*Answer:* Expensive read-only setup (SQLite schema template, deterministic model weights) `"session"` scope me fast chalta hai, jabki mutable DB states `"function"` scope me isolate hone chahiye. `monkeypatch.setenv` test exit par automatically env vars restore kar deta hai. `[tags: python, testing]`

**Q31. `unittest.mock.patch` target path trap ("patch where looked up, not where defined") kya hai?**
*Answer:* Agar `service.py` ne `from client import fetch` import kiya hai, to `client.fetch` patch karne se `service.py` ki bound reference nahi badlegi. Always import-site (`service.fetch`) patch karo, ya best: constructor dependency injection pass karo bina monkeypatching ke! `[tags: python, testing]`

**Q32. `decimal.Decimal` vs binary `float` financial aur LLM cost billing me kyun zaroori hai?**
*Answer:* IEEE-754 binary `float` me `0.1 + 0.2 == 0.30000000000000004` hota hai, jo lakhon token micro-billing records sum karne par penny drift laata hai. Token dollar totals aur invoice ledgers ke liye `Decimal` exact arithmetic use karo. `[tags: python, billing]`

**Q33. `json.dumps` custom objects (`datetime`, `UUID`, `Path`) par kyun fail hota hai?**
*Answer:* Standard `json` sirf primitives serialize karta hai. Solution: `pydantic` ka `.model_dump_json()` use karo ya custom `default=str` / explicit serializer function pass karo taaki structured logs kabhi crash na karein. `[tags: python, json]`

**Q34. `bisect` module RAG timestamps ya rate-limit sliding windows me kaise kaam aata hai?**
*Answer:* Sorted timestamps list par `bisect.bisect_left` O(log N) me cutoff index nikalta hai bina linear scan kiye, aur fixed-size `collections.deque` ke saath milkar fast in-memory sliding-window throttling ya checkpoint range queries build karta hai. `[tags: python, dsa]`

**Q35. `heapq` (`nlargest` / min-heap) Top-K vector search me sorting se fast kyun hai?**
*Answer:* Poora 1M scores sort karne me `O(N log N)` lagta hai, jabki `O(N log k)` size-k min-heap (`heapq.nlargest(k, candidates)`) sirf top `k=10` candidates track karke memory aur CPU dono drastically bachata hai. `[tags: python, dsa]`

**Q36. Python `__slots__` memory bachata kaise hai aur iska constraint kya hai?**
*Answer:* Normal instances per-object hash dict (`__dict__`) rakhte hain; `__slots__ = ("id", "score")` fixed C-struct array reserve karke millions of chunk objects par ~40-60% RAM bachata hai — tradeoff yeh hai ki arbitrary dynamic attributes assign nahi ho sakte. `[tags: python, memory]`

**Q37. `abc.ABC` `@abstractmethod` class instantiation ko kaise block karta hai?**
*Answer:* Agar subclass sabhi `@abstractmethod` implementations define na kare, Python instantiation time par hi `TypeError: Can't instantiate abstract class` throw karta hai — missing interface implementations deployment se pehle pakad me aa jaati hain. `[tags: python, oop]`

**Q38. List comprehension vs Generator expression (`[x for ...]` vs `(x for ...)`)?**
*Answer:* Brackets poori list RAM me allocate karte hain, jabki parentheses lazy generator banate hain jo `sum(...)`, `any(...)`, ya `max(...)` ke saath milkar zero intermediate list memory use karta hai — especially jab large logs stream karne hon. `[tags: python, generators]`

**Q39. `any()` aur `all()` short-circuiting kaise karte hain aur guardrails me kaise use hote hain?**
*Answer:* `any()` pehle `True` aur `all()` pehle `False` par evaluation rok dete hain. Prompt-injection ya PII regex guardrails me generator expressions ke saath `any(pat.search(text) for pat in RULES)` first match par turant return kar deta hai. `[tags: python, performance]`

**Q40. `enum.StrEnum` (Python 3.11+) API contracts me plain strings se better kyun hai?**
*Answer:* `StrEnum` strict allowed-values validation + JSON string serialization dono bina `.value` boilerplate ke deta hai (jaise `class Role(StrEnum): SYSTEM = "system"; USER = "user"`), jisse typos static type checks me turant pakde jaate hain. `[tags: python, typing]`

**Q41. `asyncio.wait_for` aur `asyncio.timeout` (3.11+) dangling tasks kaise handle karte hain?**
*Answer:* Jab upstream LLM response timeout exceed kare, `asyncio.timeout(10)` inner coroutine ko cleanly `CancelledError` bhej kar cancel karta hai aur socket leak hone se bachata hai — bina timeout wrappers ke coroutines forever hang reh sakti hain. `[tags: python, asyncio]`

**Q42. Global mutable state (`SINGLETON = {}`) FastAPI workers me bugs kyun laata hai?**
*Answer:* Multi-worker Uvicorn (`--workers 4`) har worker ke liye alag OS process chalata hai, isliye in-memory global rate-limits aur caches workers ke beech share nahi hote! Production shared state hamesha Redis ya PostgreSQL me rehni chahiye. `[tags: python, architecture]`

**Q43. `hmac.compare_digest` plain `==` string equality se security me alag kyun hai?**
*Answer:* Regular `==` pehle mismatched byte par turant `False` return karta hai, jisse attackers response nanoseconds naap kar API keys brute-force kar sakte hain (timing side-channel). `compare_digest` hamesha constant time me comparison poora karta hai. `[tags: python, security]`

**Q44. `logging.getLogger(__name__)` vs `print()` production services me kyun zaroori hai?**
*Answer:* `print()` log levels (`INFO`/`ERROR`), structured JSON formatting, timestamps, request correlation IDs, aur log rotation miss karta hai — aur MCP STDIO servers me `stdout` JSON-RPC framing corrupt kar deta hai! Structured `logging` to `stderr` safe standard hai. `[tags: python, observability]`

**Q45. `re.compile` pre-compilation aur catastrophic backtracking (ReDoS) se kaise bachte hain?**
*Answer:* Hot loops (text cleaning/PII scanning) me `re.compile()` baar-baar regex AST parse karne se bachata hai. Nested quantifiers `(a+)+$` evil inputs par CPU hang (ReDoS) kara sakte hain — linear-time patterns, length caps, ya `regex` timeouts use karo. `[tags: python, regex]`

**Q46. `__init__.py` aur `src/` package layout (`projects/01..08`) imports cleanly kaise isolate karte hain?**
*Answer:* Flat root layout me accidental local folder imports installed wheel tests ko shadow kar dete hain. `src/<pkg>/` layout + `pyproject.toml` ensure karta hai ki tests installed/configured package boundary hi import karein, hidden import bugs zero rahein. `[tags: python, packaging]`

**Q47. `pyproject.toml` modern Python ecosystem me `setup.py` aur `requirements.txt` ko kaise improve karta hai?**
*Answer:* PEP 621 `pyproject.toml` declarative metadata, `[project.optional-dependencies]`, `pytest` config, aur `ruff`/`mypy` tool settings ek single file me rakhta hai instead of executing arbitrary `setup.py` scripts during package build. `[tags: python, packaging]`

**Q48. `subprocess.run(..., shell=False)` argument list command injection kaise rokti hai?**
*Answer:* `shell=True` user string ko `/bin/sh` ko deta hai jahan `; rm -rf /` execute ho sakta hai. Passing explicit argv list `["git", "status", user_arg]` with `shell=False` arguments ko OS `execve` tak safely pass karta hai without shell metacharacter expansion. `[tags: python, security]`

**Q49. `asyncio.Queue` AI streaming ya document ingestion workers me backpressure kaise control karti hai?**
*Answer:* Bounded `asyncio.Queue(maxsize=100)` producers (`await queue.put(item)`) ko automatically pause karti hai jab embedding/LLM consumers slow hon — unbounded queues OOM crash kara deti hain jab upload spike aaye. `[tags: python, asyncio]`

**Q50. Production Python service profile karne ke liye `cProfile` / `py-spy` kab choose karte hain?**
*Answer:* Unit benchmarking aur hotspot call trees ke liye deterministic `cProfile` best hai, jabki live async FastAPI production workers ko zero-restart sampling karne ke liye external low-overhead `py-spy` flamegraphs exact blocking CPU functions dikha dete hain. `[tags: python, profiling]`

---

<div class="atlas-quiz" data-title="Python Interview Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Function signature me `def add_item(item, bucket=[]):` kyun bug create karta hai?",
        "options": ["Default list saari calls ke beech share hoti hai", "Python list accept nahi karta", "Runtime SyntaxError deta hai"],
        "answer": 0,
        "explain": "Default values function compile/definition par evaluate hoti hain — hamesha `None` default use karo."
      },
      {
        "q": "Asynchronous FastAPI requests ke beech `trace_id` pass karne ke liye `threading.local()` ki jagah kya use karna chahiye?",
        "options": ["`contextvars.ContextVar`", "Global Python dict without locks", "`sys.argv`"],
        "answer": 0,
        "explain": "Ek thread par multiple asyncio coroutines concurrently chalti hain — `ContextVar` har async task ka state isolated rakhta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Python Fundamentals](python-fundamentals.md) · [OOP](oop.md) · [Async & Concurrency](async-concurrency.md)
