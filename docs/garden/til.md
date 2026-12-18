---
title: Engineering TILs (Today I Learned)
description: Ten verified production debugging TILs with minimal runnable snippets across FastAPI, RAG, MCP, Python, SQLite, and LLM APIs.
date: 2026-12-18
tags:
  - garden
  - debugging
---

# 💡 Engineering TILs — 10 Real Production Bugs jo Humne Catch Kiye

Tutorials sirf happy path dikhate hain. Yeh 10 **Today I Learned (TIL)** entries actual codebases (`projects/01..08`) build aur test karte waqt nikli hain — har entry ke saath ek chhota runnable verification snippet hai.

!!! info "Deep-Dive Garden Notes"
    Selected TILs par full postmortems padhne ke liye dekho: [FastAPI Annotations Note](notes/fastapi-annotated-depends.md), [MCP v2 Migration](notes/mcp-v2-server-migration.md), [NIM Token Budget](notes/nim-reasoning-token-budget.md), [Hybrid RRF Calibration](notes/hybrid-rag-rrf-calibration.md), aur [Nginx SSE Buffering](notes/sse-nginx-proxy-buffering.md).

### 1. FastAPI + `from __future__ import annotations` inside `create_app()` (2026-12-10)
Jab module ke top par `from __future__ import annotations` ho, saare type hints strings ban jaate hain. Agar tum `Svc = Annotated[Service, Depends(get_svc)]` factory function ke andar define karo to FastAPI locals resolve nahi kar paata. **Fix:** `Annotated` aliases hamesha module scope par rakho.

```python
from __future__ import annotations
from typing import Annotated, get_type_hints

class Pipe: ...
AliasOK = Annotated[Pipe, "dep"]  # module scope: resolvable!

def build():
    def handler(p: AliasOK) -> str:
        return type(p).__name__
    return get_type_hints(handler, include_extras=True)

assert "p" in build()
print("TIL #1 verified:", build()["p"])
```

### 2. MCP Python SDK v2 (`2.3.0`) Renames `FastMCP` -> `MCPServer` (2026-12-12)
Purane tutorials `from mcp.server.fastmcp import FastMCP` aur `result.isError` likhte hain. MCP `2.x` me server class `MCPServer` (`mcp.server.mcpserver`) aur field snake_case `is_error` ho gaya hai.

```python
from mcp.server.mcpserver import MCPServer
import mcp.types as types

srv = MCPServer("til-demo")
res = types.CallToolResult(content=[types.TextContent(type="text", text="ok")], is_error=False)
print("TIL #2 verified:", srv.name, "is_error=", res.is_error)
```

### 3. NVIDIA NIM Reasoning Models Swallow Tiny `max_tokens` (2026-12-14)
Reasoning models (`reasoning_content` + `content` emit karne wale) pehle thinking tokens kharch karte hain. `max_tokens=20` dene par reasoning complete nahi hoti aur `message.content` `None` aata hai.

```python
def parse_nim_message(choice_message: dict) -> str:
    content = choice_message.get("content")
    if content:
        return content
    # Fallback signal when reasoning_content consumed max_tokens budget
    if choice_message.get("reasoning_content"):
        return "[truncated_during_reasoning: increase max_tokens >= 256]"
    return ""

print("TIL #3 verified:", parse_nim_message({"content": None, "reasoning_content": "Step 1..."}))
```

### 4. Lazy TTL Cache Skew Before `invalidate()` Sweep (2026-12-15)
Lazy TTL caches `get()` par expired keys delete karte hain, par `len(cache)` tab bhi stale keys ginta hai jab tak sweep na ho — aur document update par cache invalidation miss hone se deleted facts wapas serve hote hain.

```python
import time

class SafeTTLCache:
    def __init__(self, ttl_s: float = 0.05) -> None:
        self.ttl_s = ttl_s
        self._store: dict[str, tuple[float, str]] = {}

    def set(self, k: str, v: str) -> None:
        self._store[k] = (time.monotonic() + self.ttl_s, v)

    def purge_expired(self) -> int:
        now = time.monotonic()
        stale = [k for k, (exp, _) in self._store.items() if exp <= now]
        for k in stale:
            del self._store[k]
        return len(self._store)

c = SafeTTLCache(0.01)
c.set("q1", "ans")
time.sleep(0.02)
print("TIL #4 active after purge:", c.purge_expired())
```

### 5. L2 Normalization Turns Cosine Similarity Into Matrix Multiply (2026-12-16)
Agar embeddings unit-length normalized hon, to slow per-pair division loop ki jagah ek BLAS matrix multiply (`vecs @ query`) exact cosine similarities millisecond me nikal deta hai.

```python
import numpy as np

docs = np.array([[3.0, 4.0], [1.0, 0.0], [0.0, 2.0]])
docs_norm = docs / np.linalg.norm(docs, axis=1, keepdims=True)
q = np.array([0.6, 0.8])
scores = docs_norm @ q
print("TIL #5 top doc index:", int(np.argmax(scores)), "score:", round(float(scores[0]), 4))
```

### 6. Reciprocal Rank Fusion (RRF) Needs `k=60` So Rank #1 Doesn't Over-Dominate (2026-12-16)
BM25 aur Dense scores ke scales incompatible hote hain (BM25 `14.2`, cosine `0.78`). Direct weighted sum fail hota hai; `1 / (k + rank)` scale-invariant merge deta hai.

```python
def rrf_merge(dense_ranks: list[str], sparse_ranks: list[str], k: int = 60) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in (dense_ranks, sparse_ranks):
        for idx, doc_id in enumerate(ranking, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + idx)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)

print("TIL #6 RRF winner:", rrf_merge(["d2", "d1", "d3"], ["d1", "d3", "d2"])[0])
```

### 7. SQLite `PRAGMA foreign_keys = ON` Is Per-Connection, Not Global! (2026-12-17)
SQLite default me `FOREIGN KEY` constraints **ignore** karta hai jab tak har nayi connection par `PRAGMA foreign_keys = ON` execute na kiya jaaye.

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("PRAGMA foreign_keys = ON")
conn.execute("CREATE TABLE docs (id INTEGER PRIMARY KEY)")
conn.execute("CREATE TABLE chunks (id INTEGER PRIMARY KEY, doc_id INTEGER REFERENCES docs(id))")
try:
    conn.execute("INSERT INTO chunks VALUES (1, 999)")
except sqlite3.IntegrityError as exc:
    print("TIL #7 caught FK violation:", exc)
```

### 8. `pathlib.Path.resolve().is_relative_to()` Beats `startswith()` for Traversal Guards (2026-12-17)
`str(p).startswith("/tmp/safe")` trap me phans jaata hai agar path `/tmp/safe_evil/secret` ho! Always normalize `resolve()` + `.is_relative_to(root)` aur null bytes reject karo.

```python
from pathlib import Path
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp, "work").resolve()
    root.mkdir()
    evil = (root.parent / "work_evil" / "key.txt").resolve()
    assert str(evil).startswith(str(root)) is True   # naive string bug!
    assert evil.is_relative_to(root) is False        # pathlib guard catches it!
    print("TIL #8 traversal blocked cleanly")
```

### 9. Constant-Time Secret Compare Prevents Timing Side-Channels (2026-12-17)
Admin token comparison me `token == expected` short-circuit karta hai; `hmac.compare_digest` always full length compare karta hai.

```python
import hmac

assert hmac.compare_digest("atlas-secret-123", "atlas-secret-123")
assert not hmac.compare_digest("atlas-secret-123", "atlas-secret-999")
print("TIL #9 constant-time compare OK")
```

### 10. `pytest` Root `pythonpath` Injection Without `pip install -e .` (2026-12-18)
Multi-project monorepo me editable install kiye bina har subproject test chalane ke liye `pyproject.toml` me `pythonpath = ["src"]` set karna sabse clean CI pattern hai.

```toml
# projects/<project>/pyproject.toml
[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
addopts = "--cov=src --cov-fail-under=80"
```

> Want to add #11? Follow the checklist on the [Digital Garden home](index.md) and open a PR!
