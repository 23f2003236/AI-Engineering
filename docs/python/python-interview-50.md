---
title: Python Interview 50 Q&A
description: Top 50 Python backend and AI engineering interview questions with concise Hinglish answers.
tags: [python, interview]
status: evergreen
difficulty: intermediate
---

# 🎯 Python Backend & AI Engineering — Top Interview Q&A

Yeh high-frequency Python questions backend + AI Engineer rounds me baar-baar poochhe jaate hain (har Q&A flashcard deck me bhi auto-sync hota hai!).

**Q1. Mutable default argument trap kya hai (`def f(x=[])`)?**
*Answer:* Default list function definition time par ek baar create hoti hai aur saari calls me share hoti hai. Fix: `x: list | None = None` aur andar `x = [] if x is None else x`.

**Q2. `is` vs `==` me kya difference hai?**
*Answer:* `==` value equality check karta hai; `is` object identity (memory address) check karta hai — `None` ke liye hamesha `is None` use karo. Singleton sentinels (`None`, `_MISSING = object()`) ke liye `is` faster aur exact hota hai jabki custom classes `__eq__` override kar sakti hain.

**Q3. List vs Tuple vs Generator memory difference?**
*Answer:* List mutable dynamic array (`O(n)` memory); Tuple immutable fixed-size (hashable if elements hashable); Generator lazy iterator (`O(1)` memory, streams one item at a time — SSE streaming me ideal).

**Q4. `@dataclass(frozen=True, slots=True)` kab use karte hain?**
*Answer:* Immutable value objects (chunks, configs, citations) ke liye — `__slots__` per-instance `__dict__` hata kar memory bachata hai aur `frozen=True` accidental mutation rokta hai. Note: `frozen=True` sirf shallow field reassignment rokta hai; agar andar mutable `list` ho toh `tuple` use karo taaki deep immutability aur hashability rahe.

**Q5. Python GIL kya hai aur AI apps me kab impact karta hai?**
*Answer:* CPython Global Interpreter Lock ek process me ek thread ko Python bytecode chalane deta hai. LLM HTTP/DB I/O calls me GIL release hota hai (`asyncio`/threads fast rehte hain); pure Python CPU tokenization/loops me `multiprocessing` chahiye.

**Q6. Deep copy vs Shallow copy?**
*Answer:* Shallow copy (`list.copy()`) sirf outer container copy karta hai, nested dicts shared rehte hain; `copy.deepcopy()` poora nested object tree clone karta hai. LangGraph state reducers ya config overrides me shallow copy nested `messages` list mutate kar sakti hai — immutable appends ya `deepcopy` bugs bachate hain.

**Q7. Context manager (`with`) internally kaise kaam karta hai?**
*Answer:* `__enter__()` resource acquire aur `__exit__(exc_type, exc_val, tb)` exception aane par bhi guaranteed cleanup (DB connection/file close) karta hai. Multiple dynamic locks/streams manage karne ke liye `contextlib.ExitStack` / `AsyncExitStack` nested `with` pyramids hata kar clean deterministic cleanup deta hai.

**Q8. Decorators aur `functools.wraps` kyun zaroori hai?**
*Answer:* `@wraps(fn)` wrapped function ka `__name__` aur docstring preserve karta hai — FastAPI routes aur LangChain `@tool` introspection me critical hai. `@wraps` `__wrapped__` attribute bhi set karta hai jisse pytest fixtures, `inspect.signature`, aur OpenTelemetry auto-instrumentation sahi parameters read kar paate hain.

**Q9. `asyncio.gather(..., return_exceptions=True)` ka fayda?**
*Answer:* Batch LLM calls me ek call fail hone par baaki concurrent tasks abort hone se bachta hai aur exception objects list me return karta hai inspect karne ke liye.

**Q10. `Protocol` (structural subtyping) vs `ABC`?**
*Answer:* `ABC` explicit inheritance require karta hai; `Protocol` duck-typing static check deta hai (`Embedder` / `LLM` interfaces bina inheritance coupling ke mock/swap ho sakte hain). Runtime check ke liye `@runtime_checkable` lagaya jaa sakta hai, par static type checking (`mypy`/`pyright`) zero runtime cost par interfaces verify karta hai.

**Q11. Python `dict` O(1) lookup aur insertion order kaise maintain karta hai?**
*Answer:* Compact hash table + dense insertion-ordered array (Python 3.7+ guaranteed). Key hash SipHash se randomized hoti hai collision attacks rokne ke liye. Jab load factor ~2/3 paar hota hai toh table resize O(N) spike kar sakta hai aur keys hashable (`str`, `int`, frozen tuple) hona mandatory hai.

**Q12. `__new__` vs `__init__`?**
*Answer:* `__new__` instance create/return karta hai (immutable subclassing/singletons me use hota hai); `__init__` already-created instance ko initialize karta hai. Normal domain classes me sirf `__init__` ya `@classmethod` factories use karo; `__new__` rare metaclasses/immutable subclasses ke liye reserve rakho.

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
      }
    ]
  }
  </script>
</div>

**Related:** [Python Fundamentals](python-fundamentals.md) · [OOP](oop.md) · [Async & Concurrency](async-concurrency.md)
