---
title: FastAPI Foundations
---

# FastAPI Foundations — Routes, Pydantic, Validation aur Dependency Injection

## 1. Introduction

FastAPI = Starlette (ASGI web framework) + Pydantic (validation) + developer experience ka
sum. Is chapter me core mechanics seekhte hain — path/query params, request bodies, response
models, HTTP errors, dependency injection — aur pehli API chala ke dekhte hain. Har concept
AI context me introduce hota hai, kyunki tumhare endpoints aage LLM calls wrap karenge.

## 2. Why does this exist?

Backend ka kaam: **untrusted input ko validated data me convert karna, business logic
chalana, reliable responses dena.** Flask minimal hai (validation manual), Django heavy
(full-stack ORM admin sab). FastAPI sweet spot hai for API services: type-hint driven
validation + async + auto docs. AI Engineering me yeh stack ka standard ban chuka hai.

## 3. Learning objectives

- ASGI/Uvicorn ka role samajhna
- Path/query/body params + Pydantic models + response models
- Validation errors (422) ka handling
- HTTPException + status codes
- Dependency injection — config, auth, DB pattern

## 4. Prerequisites

[Networking & Web](../computer-science/networking-web.md) + [OOP](../python/oop.md)
(Pydantic dataclass-jaisa hai but validation ke saath).

## 5. Conceptual explanation

### ASGI aur Uvicorn

- **ASGI** = async server-gateway interface — server ↔ app ka standard contract (WSGI ka
  async successor). **Uvicorn** = ASGI server (production me Uvicorn + Gunicorn workers
  yaHypercorn); **FastAPI** = app framework jo ASGI app banata hai.
- Flow: `uvicorn main:app --reload` — dev mode; production: multiple workers + no reload.

### Pehla app

```python
# main.py
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Atlas AI API", version="0.1.0")

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=512, ge=1, le=4096)

class ChatResponse(BaseModel):
    reply: str
    total_tokens: int

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if req.message.strip().lower() == "crash":
        raise HTTPException(status_code=400, detail="test error path")
    # yahan LLM call hogi (Part 08.3 / Project 02 me)
    return ChatResponse(reply=f"echo: {req.message}", total_tokens=len(req.message) // 4)

@app.get("/items/{item_id}")
def read_item(item_id: int, verbose: bool = Query(default=False)) -> dict:
    return {"item_id": item_id, "verbose": verbose}
```

- `ChatRequest` — body validation: constraints (`Field`) se galat input 422 pe reject
  hota hai **business logic ke pehle hi**. LLM apps me `max_length` critical hai (cost +
  injection surface control).
- `response_model` — output contract + docs; extra fields filter ho jaate hain (accident
  se secrets leak hone se bhi bachata hai).
- Path param `item_id: int` — type hint = validation ("abc" → 422 automatic).
- Run: `uvicorn main:app --reload` → `http://127.0.0.1:8000/docs` interactive OpenAPI UI.

### Dependency injection

```python
from fastapi import Depends

def get_settings() -> dict:
    return {"llm_base_url": "...", "rate_limit": 60}     # cached singleton pattern bhi hai

def get_current_user(authorization: str = "") -> str:    # simplified
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing token")
    return authorization[7:]

@app.post("/secure/chat")
def secure_chat(
    req: ChatRequest,
    settings: dict = Depends(get_settings),
    user: str = Depends(get_current_user),
) -> dict:
    return {"user": user, "rate_limit": settings["rate_limit"], "reply": "ok"}
```

DI ka benefit: **testability** — test me `app.dependency_overrides[get_settings] = lambda: {...}`
se real config/DB/LLM ko fake se replace karte hain. Sub-dependencies, generators with
cleanup (DB sessions), aur caching (per-request `use_cache`) sab supported hain.

### Response models + status codes

```python
from fastapi import status

@app.post("/documents", status_code=status.HTTP_201_CREATED)
def create_document(req: DocumentIn) -> DocumentOut: ...
```

201 for creation, 204 for delete (no body), 422 validation (FastAPI automatic), custom
HTTPException for business errors. Consistent error shape: `{"detail": "..."}` — ya
custom exception handlers.

## 6. Internal working

Request → Uvicorn (ASGI) → routing → dependency resolution → Pydantic validation →
endpoint function → response serialization (response_model filter) → JSON. Async endpoints
event loop pe chalte hain; sync endpoints threadpool me (dono supported —
[async chapter](../python/async-concurrency.md) ka rule: async libs use karo to async def).

## 7. Visual explanation

```mermaid
sequenceDiagram
    participant Client
    participant U as Uvicorn (ASGI)
    participant F as FastAPI router
    participant V as Pydantic validation
    participant H as Handler (your code)

    Client->>U: POST /chat (JSON)
    U->>F: route match /chat
    F->>V: ChatRequest model
    V-->>F: 422 (invalid) ya validated object
    F->>H: handler(validated, deps...)
    H-->>F: ChatResponse
    F-->>Client: 200 JSON (response_model filtered)
```

**Diagram kya batata hai:** validation framework ka kaam hai, tumhara nahi — handler ko
hamesha **validated data** milta hai. Yeh security + correctness ka base hai.

## 8. Code demonstration — complete runnable mini-app + test

```python
# test_foundation.py — pytest + httpx TestClient (koi server start nahi karna padta)
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"

def test_chat_echo():
    r = client.post("/chat", json={"message": "RAG kya hai?"})
    assert r.status_code == 200
    body = r.json()
    assert body["reply"].startswith("echo:")

def test_chat_validation_rejects_empty():
    r = client.post("/chat", json={"message": ""})
    assert r.status_code == 422          # FastAPI validation error
    assert "detail" in r.json()

def test_chat_rejects_bad_temperature():
    r = client.post("/chat", json={"message": "hi", "temperature": 99})
    assert r.status_code == 422

def test_path_param_type_check():
    r = client.get("/items/abc")
    assert r.status_code == 422
```

## 9. Line-by-line explanation

- `TestClient(app)` — ASGI app ko in-process call karta hai (httpx pe based) — fast,
  network-free tests.
- Validation tests **framework behaviour** verify karte hain — yeh regression guard hai:
  agar koi `Field` constraint hat gaya to test fail (intent preserved).
- Empty message case — LLM endpoint me empty input = wasted billing + weird UX; boundary
  pe pakdo.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    pip install "fastapi[standard]" httpx pytest
    uvicorn main:app --reload        # dev server → /docs
    pytest -v
    ```

=== "Linux / Bash"

    ```bash
    pip3 install "fastapi[standard]" httpx pytest
    uvicorn main:app --reload        # dev server → /docs
    pytest -v
    ```

## 11. Expected output

```text
tests/test_foundation.py::test_health PASSED
tests/test_foundation.py::test_chat_echo PASSED
tests/test_foundation.py::test_chat_validation_rejects_empty PASSED
tests/test_foundation.py::test_chat_rejects_bad_temperature PASSED
tests/test_foundation.py::test_path_param_type_check PASSED
5 passed
```

(`/docs` UI me Swagger interactive forms dikhte hain — manual curl testing ka shortcut.)

## 12. Practical application

- Project 02 (LLM Gateway): `/chat`, `/chat/stream`, `/health` isi shape me.
- Production pattern: routers (APIRouter) se module-wise grouping, services layer me
  business logic, dependencies se cross-cutting concerns.

## 13. Common mistakes

- **`async def` me blocking call** (`requests`, `time.sleep`) — event loop freeze;
  async libs ya sync `def` (threadpool) use karo.
- **Validation loose rakhna** — LLM endpoints pe max_length/allowed values define karo.
- **Business logic routes me** — thin handlers, services layer; testability upgrade.
- **Secrets response me leak** — response_model se filter; repr of Pydantic models ko
  logs me mat daalo.

## 14. Performance aur security

- **Performance:** async I/O paths; response caching (`Cache-Control`/Redis); Uvicorn
  workers = CPU cores; streaming for LLM outputs.
- **Security:** input validation (Pydantic) first line; auth via dependencies;
  CORS explicit origins ([advanced chapter](fastapi-advanced.md)); rate limiting.

## 15. Exercises

1. `/items/{item_id}` me negative id reject karo (Path constraint).
2. Ek `/summarise` endpoint banao — request me `text` (max 20000), response me
   `summary` + `word_count`.
3. Dependency override test likho: fake settings inject karke assert karo.
4. Custom exception handler: `AppError` → 400 with structured body.

**Answers:** 1 — `Path(ge=1)`; 2 — response_model + Field constraints; 3 —
`app.dependency_overrides[get_settings] = ...`; 4 — `@app.exception_handler(AppError)`.

## 16. Interview Questions

**Q1. FastAPI validation kaise kaam karta hai?**
*Answer:* Pydantic models + type hints se request data validate/convert hota hai
(422 errors automatic); response_model serialization + filtering. Errors me field-level
details aate hain. Trade-off yeh hai ki deeply nested dynamic blobs `dict[str, Any]` me pass karne par validation bypass ho jaata hai — explicit tight schemas aur max string lengths lagao.

**Q2. Dependency injection ka fayda?**
*Answer:* Cross-cutting concerns (config, auth, DB) ko pluggable banata hai; test me
overrides se fake dependencies; lifecycle management (yield-cleanup) built-in. Isse hum `app.dependency_overrides` se bina monkeypatching ke exact mock LLM ya temporary test SQLite store inject karke clean API integration tests chalate hain.

**Q3. Sync vs async endpoint kab?**
*Answer:* Async libs (httpx, asyncpg) use karo → `async def`. Sync-only libs → plain
`def` (FastAPI threadpool me chalata hai, loop block nahi hota). Blocking call in
async def = loop freeze bug.

**Q4. Pydantic v1 vs v2 — key differences?**
*Answer:* v2: Rust core (5–50× faster validation), `model_validate_json`, updated syntax
(`Field`, `ConfigDict`). FastAPI current versions v2 use karte hain — tutorials me purana
`.dict()`/`class Config` pattern dekho to v2 equivalent samajho.

## 17. Quick Revision

- Uvicorn = ASGI server; FastAPI = app; Pydantic = validation.
- Handler ko validated data milta hai; 422 automatic; response_model = output contract.
- DI = testability + pluggable concerns.
- TestClient se network-free tests; validation regression tests rakho.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — FastAPI Foundations">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Agar tum `async def` endpoint ke andar blocking `requests.get()` ya `time.sleep()` chala do to kya hoga?",
        "options": ["FastAPI automatically threadpool me bhej dega", "Pura asyncio event loop freeze ho jayega", "422 error aayega"],
        "answer": 1,
        "explain": "Blocking calls `async def` me event loop block karti hain; async clients (httpx.AsyncClient) ya sync `def` use karo."
      },
      {
        "q": "Pydantic v2 me dict conversion ka current method kaunsa hai?",
        "options": [".dict()", ".model_dump()", ".to_json_dict()"],
        "answer": 1,
        "explain": "Pydantic v2 me `.dict()` legacy hai; `.model_dump()` aur `.model_validate_json()` current APIs hain."
      }
    ]
  }
  </script>
</div>

- [FastAPI Advanced](fastapi-advanced.md) — auth, DB, architecture
- [AI APIs with FastAPI](ai-apis-fastapi.md) — streaming/RAG endpoints
- [Async & Concurrency](../python/async-concurrency.md) — loop discipline

## 19. References

- FastAPI docs — [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) (verified 2026-12-18)
- Pydantic v2 — [docs.pydantic.dev/latest](https://docs.pydantic.dev/latest/) (verified 2026-12-18)
- Uvicorn — [uvicorn.dev](https://uvicorn.dev/) (verified 2026-12-18)
