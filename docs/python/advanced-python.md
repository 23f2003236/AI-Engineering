---
title: Advanced Python
---

# Advanced Python — Iterators, Generators, Decorators, Exceptions aur Typing

## 1. Introduction

Yeh chapter wo Python hai jo "advanced" jobs aur AI frameworks ka actual core hai. LLM
**streaming** generators se aati hai, FastAPI ke `Depends` decorators aur context managers se
power leta hai, aur Pydantic typing system pe khada hai. Is chapter ke concepts ko properly
samajh lo — inhi par Parts 06–13 khade hain.

## 2. Why does this exist?

Ek scenario: tumhara LLM 5000 tokens ka answer generate karta hai, 20 seconds. Bina streaming
ke: user 20 sec blank screen dekhega, phir poora answer. Generators se: pehla token 1 second
me user ko dikhta hai, baaki tokens aate-aaate render. Yeh "incremental data ka engineering"
hi advanced Python ka sweet spot hai.

## 3. Learning objectives

- Iterator protocol (`__iter__`/`__next__`) aur iteration protocol
- Generators (`yield`), generator expressions, `yield from`
- Decorators — with arguments, `functools.wraps`
- Context managers (`with`, `__enter__/__exit__`, `contextlib`)
- Exceptions hierarchy + custom exceptions + exception chaining
- File handling, pathlib, JSON/CSV serialization
- Typing: generics, protocols, TypedDict, `Optional`, modern syntax

## 4. Prerequisites

[OOP](oop.md) — dunder methods ka concept.

## 5. Conceptual explanation

### Iterators — iteration ki machinery

Iteration protocol do parts me hai: **iterable** (`__iter__` — iterator deta hai) aur
**iterator** (`__next__` — agla item, ya `StopIteration`). `for` loop isi protocol pe chalta hai:

```python
class Countdown:
    def __init__(self, n: int):
        self.n = n
    def __iter__(self):
        return self
    def __next__(self):
        if self.n <= 0:
            raise StopIteration
        self.n -= 1
        return self.n + 1

print(list(Countdown(3)))   # [3, 2, 1]
```

### Generators — lazy sequences

Generator = function with `yield`. Call par execute nahi hota — ek generator object banta hai;
har `next()` par function agle `yield` tak chalta hai, state **yaad** rakhta hai, phir pause.

```python
def token_stream(text: str, chunk: int = 4):
    """Text ko tokens ki tarah stream karo — LLM streaming ka mock."""
    for i in range(0, len(text), chunk):
        yield text[i:i+chunk]

stream = token_stream("RAG makes LLMs grounded", 5)
print(next(stream))    # 'RAG m'
print(next(stream))    # 'akes '
# ...state preserved between calls

# Ek hi baar consume hota hai:
for t in token_stream("abc def ghi", 4):
    print(t, end="|")   # abc |def |ghi|
```

**Generator expressions** — memory-efficient comprehensions:

```python
total = sum(len(line) for line in open("big.txt"))   # poori file memory me nahi
```

`yield from` nested generators delegate karta hai. Generators ka killer feature: **infinite
sequences + pipeline composition** (data streams through stages without materialising).

### Decorators — functions ko functions se enhance karna

Decorator = function jo function leta hai, enhanced version return karta hai. `@decorator`
sirf syntax sugar hai: `f = decorator(f)`.

```python
import functools, time

def timed(func):
    @functools.wraps(func)              # metadata preserve (naam, docstring)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            ms = (time.perf_counter() - start) * 1000
            print(f"{func.__name__} took {ms:.1f} ms")
    return wrapper

@timed
def slow_sum(n: int) -> int:
    return sum(range(n))

slow_sum(10_000_000)
```

**Decorator with arguments** = factory of decorators:

```python
def retry(max_attempts: int = 3, delay: float = 0.5):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception:
                    if attempt == max_attempts:
                        raise
                    time.sleep(delay * (2 ** (attempt - 1)))   # exponential backoff!
        return wrapper
    return decorator

@retry(max_attempts=3, delay=0.2)
def flaky_api_call() -> str:
    ...
```

Yeh `retry` decorator **literally production LLM code** hai — [Part 14](../production-ai/reliability-observability.md)
me isko LLM errors ke specific types (429, 5xx) ke saath refine karenge.

### Context managers — guaranteed cleanup

`with` statement resource lifecycle manage karta hai — file khuli to **hamesha** band hogi,
error aaye ya na aaye.

```python
class ManagedDB:
    def __init__(self, uri: str):
        self.uri = uri
    def __enter__(self):
        print("connection open")
        return self                 # with-target ko milta hai
    def __exit__(self, exc_type, exc, tb):
        print("connection closed (even on error)")
        return False                # False = exception propagate; True = swallow

with ManagedDB("postgres://...") as db:
    print("query chala")

# contextlib se — short version
from contextlib import contextmanager

@contextmanager
def timer(label: str):
    start = time.perf_counter()
    try:
        yield                        # with-body yahan execute hota hai
    finally:
        print(f"{label}: {time.perf_counter() - start:.2f}s")

with timer("rag pipeline"):
    ...
```

### Exceptions — engineering-grade error handling

```python
class LLMError(Exception):
    """Base — app ka apna exception hierarchy."""

class LLMAuthError(LLMError): pass        # 401/403
class LLMRateLimitError(LLMError):        # 429
    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after

class LLMTimeoutError(LLMError): pass

try:
    ...
except LLMRateLimitError as e:
    wait = e.retry_after or 30
    print(f"Rate limited, {wait}s baad retry")
except LLMError:
    print("LLM provider issue")           # catch-all for our hierarchy
```

Hierarchy design ka benefit: callers **specific** problems ko handle kar sakte hain without
parsing strings. `raise NewError(...) from original_err` — chaining se root cause preserve
hota hai (traceback me dikhta hai). `try/except/else/finally`: `else` = no-exception path,
`finally` = always.

### Files, pathlib, JSON, CSV

```python
from pathlib import Path
import json, csv

docs_dir = Path("data/docs")
docs_dir.mkdir(parents=True, exist_ok=True)

out_path = docs_dir / "chunk_01.json"
out_path.write_text(json.dumps({"id": 1, "text": "..."}, ensure_ascii=False), encoding="utf-8")

data = json.loads(out_path.read_text(encoding="utf-8"))

with (docs_dir / "meta.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "title"])
    writer.writeheader()
    writer.writerow({"id": 1, "title": "RAG Guide"})
```

`pathlib` strings se zyada safe hai (`/` operator cross-platform), aur `glob("*.pdf")`
pattern matching deta hai — document ingestion ka core tool.

### Typing — annotations jo engineering banati hain

```python
from typing import Any, Generic, TypeVar, TypedDict, Protocol

T = TypeVar("T")

class Result(Generic[T]):
    """Generic wrapper — T koi bhi type ho sakta hai."""
    def __init__(self, value: T, error: str | None = None):
        self.value, self.error = value, error

class Message(TypedDict):
    role: str
    content: str

def last_message(history: list[Message]) -> Message | None:
    return history[-1] if history else None

# Modern syntax: list[dict] (3.9+), str | None (3.10+) — typing.List ki zaroorat nahi
```

**Runtime note:** type hints Python enforce nahi karta — tooling (mypy/pyright), IDE aur
**Pydantic** (runtime validation) inhi annotations ko use karta hai. `Optional[X]` =
`X | None`.

## 6. Internal working

- Generators frames stack par nahi rahte — heap me suspend state (locals + instruction
  pointer) ke saath. Isliye thousands of generators sasti cheez hai.
- Decorators import time par ek baar apply hote hain; `functools.wraps` nahi lagaya to
  `func.__name__` aur docstring kho jaate hain (debugging + tooling break).
- `with` block enter/exit CPython me synchronous hai; async versions (`async with`,
  `__aenter__/__aexit__`) async chapter me aayenge.

## 7. Visual explanation

```mermaid
sequenceDiagram
    participant C as Caller (RAG pipeline)
    participant G as Generator (token_stream)
    participant M as Model/API

    C->>G: for token in stream
    G->>M: HTTP stream request
    M-->>G: chunk 1
    G-->>C: yield token 1 (pause)
    C->>G: next iteration
    M-->>G: chunk 2
    G-->>C: yield token 2
    Note over G,M: State preserved har pause par
```

**Diagram kya batata hai:** generator ek "pausable pipeline" hai — har yield par caller ko
data milta hai, aur generator apni state ke saath paused rehta hai jab tak next `next()` na
aaye. Yeh exactly SSE streaming ka client-side pattern hai.

## 8. Code demonstration — complete example

```python
# streaming_mock.py — generator pipeline: read → filter → transform
def read_chunks(path: str, size: int = 8):
    with open(path, "r", encoding="utf-8") as f:
        while True:
            block = f.read(size)
            if not block:
                break
            yield block

def nonempty_upper(chunks):
    for c in chunks:
        c = c.strip()
        if c:
            yield c.upper()

if __name__ == "__main__":
    with open("sample.txt", "w", encoding="utf-8") as f:
        f.write("rag is\npowerful\n\nfor ai")
    pipeline = nonempty_upper(read_chunks("sample.txt", size=4))
    print(list(pipeline))
```

## 9. Line-by-line explanation

- `read_chunks` lazy hai — 100GB file par bhi chal sakta hai (sirf `size` bytes memory me).
- `nonempty_upper(read_chunks(...))` — **pipeline composition**: do generators chain ho gaye;
  koi intermediate list nahi bani.
- `list(pipeline)` — final materialisation; is se pehle kuch bhi compute nahi hua tha (lazy).

## 10. Execution aur 11. Expected output

```text
['RAG ', 'IS P', 'OWER', 'FUL ', 'FOR ', 'AI']
```

(Chunk boundaries words ke beech cut kar sakte hain — isliye production chunkers sentence
boundaries use karte hain, [ingestion chapter](../rag/ingestion-chunking.md) me.)

## 12. Practical application

- **Streaming LLM responses:** OpenAI/NVIDIA clients generators return karte hain (`iter_lines`).
- **FastAPI:** streaming responses generator-backed hote hain.
- **Retry decorators:** LLM calls ke 429/5xx handle karne ka standard pattern.
- **Context managers:** DB sessions, HTTP clients, file locks — resource safety.
- **Custom exceptions:** structured error handling + API error responses.

## 13. Common mistakes

- **Generator reuse** — exhausted generator dobara iterate par empty; fresh generator banao
  ya list me materialise karo.
- **`return` inside generator confusion** — `return x` generator me `StopIteration(value)`
  hai; values `yield` se hi aati hain.
- **Decorator me `functools.wraps` missing** — tooling/debugging degraded.
- **Bare `except:`** — `SystemExit`/`KeyboardInterrupt` bhi pakad leta hai; specific exceptions.
- **`open()` bina `with` ke** — file descriptor leak; Windows me file lock issue bhi.
- **Mutable in `__exit__` swallowing** — `return True` har exception ko chhupa deta hai;
  careful raho.

## 14. Performance aur security

- **Performance:** generators = constant memory for streams; `list()` materialise only when
  needed. `functools.lru_cache` pure functions ko memoise karta hai.
- **Security:** JSON from untrusted sources → schema validate (Pydantic) + size caps;
  `yaml.load` me `Loader=SafeLoader`; pickle user data par **kabhi nahi** (arbitrary code
  execution risk).

## 15. Exercises

1. `@retry` decorator ko enhance karo: sirf specified exceptions par retry ho
   (`retry_on=(LLMRateLimitError,)`).
2. `Chunk` dataclass stream karne wala generator likho jo list of chunks lazy yield kare.
3. JSON file reader with `json.loads` error handling — corrupt file par clear error message.
4. `contextmanager` se temp-directory context banao (`with temp_dir(): ...`).

**Answers (verification):**

```python
def retry(max_attempts=3, delay=0.5, retry_on=(Exception,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except retry_on:
                    if attempt == max_attempts:
                        raise
                    time.sleep(delay * (2 ** (attempt - 1)))
        return wrapper
    return decorator
```

#3 — `try/except json.JSONDecodeError` with a helpful message including path; #4 —
`tempfile.mkdtemp()` + yield + `finally: shutil.rmtree()`.

## 16. Interview Questions

**Q1. Generator vs list — kab kya?**
*Answer:* List = materialised collection (indexing, len, multiple passes). Generator = lazy
stream (single pass, constant memory, infinite possible). Streaming LLM tokens → generator;
small config list → list.

**Q2. Decorator internally kya karta hai?**
*Answer:* `@dec` → `func = dec(func)`. Closures capture; `wraps` metadata preserve karta
hai. Decorator-with-args ek extra factory layer hai. FastAPI route decorators aur Pydantic validators me `@functools.wraps` bhool jaane par OpenAPI signatures aur function metadata corrupt ho jaate hain.

**Q3. Custom exception hierarchy kyun banate hain?**
*Answer:* Callers ko specific failure types handle karne deta hai bina string-matching ke;
catch-all base se broad handling + logging clean hoti hai; chaining (`from`) root cause
preserve karti hai.

**Q4. `with` statement ka guarantee kya hai?**
*Answer:* `__exit__` always executes on normal completion or exception — resource cleanup
ka deterministic guarantee (RAII-style). Async resources ke liye `async with`. File handles, DB transactions, aur HTTP client pools agar plain `close()` par chhode jaayein toh intermediate exceptions par descriptor leak karke server crash kar sakte hain.

## 17. Quick Revision

- Iterators protocol-based; generators = `yield` + lazy state.
- Decorators: `@timed`, `@retry` — production LLM code ke staples.
- Context managers = guaranteed cleanup; `contextlib` se easy.
- Exception hierarchy + chaining = structured error handling.
- pathlib + explicit encoding = file handling hygiene.
- Typing = tooling + Pydantic validation ka base.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Advanced Python">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Gigabyte-scale log files ya streaming SSE tokens process karne ke liye list ke bajaye generator (`yield`) kyun better hai?",
        "options": ["O(1) memory footprint — ek item at a time produce hota hai", "Generators JSON encrypt karte hain", "Generators CPU threads skip karte hain"],
        "answer": 0,
        "explain": "Generators compute values lazily without loading the entire sequence into RAM."
      }
    ]
  }
  </script>
</div>

- [Python Engineering](python-engineering.md) — tests in patterns ko validate karte hain
- [Async & Concurrency](async-concurrency.md) — async generators aur streams
- [LLM API Fundamentals](../generative-ai/llm-api-fundamentals.md) — streaming ka real use

## 19. References

- Generators — [docs.python.org/3/reference/expressions.html#yieldexpr](https://docs.python.org/3/reference/expressions.html#yieldexpr) (verified 2026-12-18)
- contextlib — [docs.python.org/3/library/contextlib.html](https://docs.python.org/3/library/contextlib.html) (verified 2026-12-18)
- Typing — [docs.python.org/3/library/typing.html](https://docs.python.org/3/library/typing.html) (verified 2026-12-18)
