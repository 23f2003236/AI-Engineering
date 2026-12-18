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
*Answer:* `==` value equality check karta hai; `is` object identity (memory address) check karta hai — `None` ke liye hamesha `is None` use karo.

**Q3. List vs Tuple vs Generator memory difference?**
*Answer:* List mutable dynamic array (`O(n)` memory); Tuple immutable fixed-size (hashable if elements hashable); Generator lazy iterator (`O(1)` memory, streams one item at a time — SSE streaming me ideal).

**Q4. `@dataclass(frozen=True, slots=True)` kab use karte hain?**
*Answer:* Immutable value objects (chunks, configs, citations) ke liye — `__slots__` per-instance `__dict__` hata kar memory bachata hai aur `frozen=True` accidental mutation rokta hai.

**Q5. Python GIL kya hai aur AI apps me kab impact karta hai?**
*Answer:* CPython Global Interpreter Lock ek process me ek thread ko Python bytecode chalane deta hai. LLM HTTP/DB I/O calls me GIL release hota hai (`asyncio`/threads fast rehte hain); pure Python CPU tokenization/loops me `multiprocessing` chahiye.

**Q6. Deep copy vs Shallow copy?**
*Answer:* Shallow copy (`list.copy()`) sirf outer container copy karta hai, nested dicts shared rehte hain; `copy.deepcopy()` poora nested object tree clone karta hai.

**Q7. Context manager (`with`) internally kaise kaam karta hai?**
*Answer:* `__enter__()` resource acquire aur `__exit__(exc_type, exc_val, tb)` exception aane par bhi guaranteed cleanup (DB connection/file close) karta hai.

**Q8. Decorators aur `functools.wraps` kyun zaroori hai?**
*Answer:* `@wraps(fn)` wrapped function ka `__name__` aur docstring preserve karta hai — FastAPI routes aur LangChain `@tool` introspection me critical hai.

**Q9. `asyncio.gather(..., return_exceptions=True)` ka fayda?**
*Answer:* Batch LLM calls me ek call fail hone par baaki concurrent tasks abort hone se bachta hai aur exception objects list me return karta hai inspect karne ke liye.

**Q10. `Protocol` (structural subtyping) vs `ABC`?**
*Answer:* `ABC` explicit inheritance require karta hai; `Protocol` duck-typing static check deta hai (`Embedder` / `LLM` interfaces bina inheritance coupling ke mock/swap ho sakte hain).

**Q11. Python `dict` O(1) lookup aur insertion order kaise maintain karta hai?**
*Answer:* Compact hash table + dense insertion-ordered array (Python 3.7+ guaranteed). Key hash SipHash se randomized hoti hai collision attacks rokne ke liye.

**Q12. `__new__` vs `__init__`?**
*Answer:* `__new__` instance create/return karta hai (immutable subclassing/singletons me use hota hai); `__init__` already-created instance ko initialize karta hai.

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
