---
title: FastAPI Annotated Dependencies & Scope Trap
description: Postmortem on why defining Annotated Depends aliases inside create_app() triggers 422 validation errors with PEP 563 postponed annotations.
date: 2026-12-10
tags:
  - garden
  - fastapi
  - debugging
---

# 🔍 Note: FastAPI `Annotated` Depends + `from __future__ import annotations`

## Problem Symptom
Project 04 (`04-production-rag`) ki API build karte waqt ek ajeeb bug mila: FastAPI app cleanly boot hoti thi, OpenAPI schema bhi generate ho raha tha, lekin `/v1/query` aur `/v1/ingest` par har request `422 Unprocessable Content` fail ho rahi thi — keh rahi thi ki dependency query parameter `pipe` missing hai!

## Root Cause (PEP 563 + Local Scope Closure)
Python me jab file ke top par `from __future__ import annotations` likha ho, tab saare function annotations runtime par evaluate hone ke bajay **plain strings** (`"PipeDep"`) ban jaate hain.

FastAPI endpoint signature inspect karte waqt `typing.get_type_hints(endpoint)` call karta hai, jo annotation strings ko **module globals** (`sys.modules[fn.__module__].__dict__`) me resolve karta hai — enclosing `create_app()` function ke local variables me nahi!

Agar tumne dependency alias ko app factory ke andar rakha:

```python
from __future__ import annotations
from typing import Annotated

def create_app():
    ServiceDep = Annotated[MyService, "dep"]  # ❌ local variable inside create_app!
    def query(svc: ServiceDep): ...           # annotation stored as string "ServiceDep"
```

FastAPI ko `"ServiceDep"` globals me nahi milta, fallback karke string name se treat karta hai, aur tumhara internal `ServiceDep` client-provided HTTP parameter ban jaata hai!

## Working Verification Snippet

```python
from __future__ import annotations
from typing import Annotated, get_type_hints

class RagService:
    pass

# ✅ Module-scope alias: globals me resolve hota hai
ServiceDep = Annotated[RagService, "Depends(get_service)"]

def make_broken_and_fixed():
    LocalAlias = Annotated[RagService, "Depends(get_service)"]

    def broken(svc: LocalAlias) -> str:
        return "fail"

    def fixed(svc: ServiceDep) -> str:
        return "ok"

    try:
        get_type_hints(broken, include_extras=True)
        print("Unexpected pass for broken")
    except NameError as exc:
        print("Broken caught NameError:", exc)

    resolved = get_type_hints(fixed, include_extras=True)
    print("Fixed resolved extras:", resolved["svc"])

make_broken_and_fixed()
```

## Production Rule
1. `Annotated[..., Depends(...)]` aliases **hamesha module top-level** par define karo, factory functions (`create_app`) ke andar kabhi nahi.
2. App-wide shared dependencies ke liye `src/<pkg>/deps.py` file alag rakho aur route files me import karo.
3. Har new endpoint par `TestClient` happy-path + missing-auth test likho taaki `422` dependency drift turant catch ho.

## Debugging & Interview Notes
- **Symptom Signature:** Startup par koi error nahi aata, OpenAPI docs `/docs` load hota hai, lekin docs me tumhari internal service dependency ek required query parameter ke roop me dikhti hai aur runtime call par `422 Field required` return hota hai.
- **Kya `from __future__ import annotations` hata dena chahiye?** Nahi — postponed annotations circular imports rokte hain aur typing speed improve karte hain; sirf dependency injection aliases ko module namespace me rakhna clean architectural discipline hai.
- **Related Reference:** [FastAPI Foundations](../../fastapi/fastapi-foundations.md) · [Project 04 Production RAG](../../projects/04-production-rag.md).
