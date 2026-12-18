---
title: Python Cheatsheet
tags: [cheatsheet, python]
---
# 🐍 Python One-Page Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

```python
# Data structures & comprehensions
squares = {x: x * x for x in range(10) if x % 2 == 0}
unique = list(dict.fromkeys(["a", "b", "a"]))  # order-preserving dedupe

# Dataclass + typing + Protocol
from dataclasses import dataclass
from typing import Protocol, Literal

@dataclass(frozen=True, slots=True)
class Chunk:
    id: str
    text: str

class Embedder(Protocol):
    def embed(self, text: str) -> list[float]: ...

# Context manager & generator
from contextlib import contextmanager
@contextmanager
def timer(name: str):
    import time; t0 = time.perf_counter()
    try: yield
    finally: print(f"{name}: {(time.perf_counter()-t0)*1000:.1f}ms")

# Async bounded concurrency
import asyncio
async def fetch_all(urls, fn):
    sem = asyncio.Semaphore(5)
    async def one(u):
        async with sem: return await fn(u)
    return await asyncio.gather(*(one(u) for u in urls), return_exceptions=True)
```

- **GIL Rule:** `asyncio` / `ThreadPoolExecutor` for I/O-bound (HTTP/LLM/DB); `ProcessPoolExecutor` for CPU-bound pure Python.
- **Testing:** `pytest` fixtures + `monkeypatch` + `unittest.mock.AsyncMock`.
