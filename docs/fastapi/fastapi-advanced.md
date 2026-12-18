---
title: FastAPI Advanced
---

# FastAPI Advanced — Auth, Middleware, Database aur Project Architecture

## 1. Introduction

Abhi tak tumne single-file API dekha. Production backend me: authentication, database,
middleware, configuration, layered architecture, testing — sab discipline chahiye. Yeh
chapter wo layer add karta hai; next chapter ([AI APIs](ai-apis-fastapi.md)) isi structure
par LLM/RAG endpoints banayega.

## 2. Why does this exist?

"Chalta hai" backend aur "sambhale ja" backend me difference: jab 10k users aaye, jab ek
module me bug aaye, jab team me 4 log kaam karein — tab structure + auth + DB discipline
decide karti hai ki ship hoga ya nahi.

## 3. Learning objectives

- Middleware + CORS ka configuration
- JWT authentication + password hashing (bcrypt/argon2)
- SQLAlchemy + PostgreSQL integration + Alembic migrations
- Application factory + layered architecture (routers/services/repositories)
- Config management (pydantic-settings) + logging + background tasks

## 4. Prerequisites

[FastAPI Foundations](fastapi-foundations.md) + [DBMS Fundamentals](../databases/dbms-fundamentals.md).

## 5. Conceptual explanation

### Middleware aur CORS

Middleware = har request/response par chalne wala filter chain (logging, timing, request
IDs, auth pre-checks):

```python
import time, uuid
from fastapi import FastAPI, Request

app = FastAPI()

@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    start = time.perf_counter()
    response = await call_next(request)              # andar ki pipeline
    ms = (time.perf_counter() - start) * 1000
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Response-Time-ms"] = f"{ms:.1f}"
    print(f"[{request_id}] {request.method} {request.url.path} {ms:.1f}ms")
    return response
```

**CORS** — browser security: doosre origin se API calls allow karna:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.atlas.example"],   # production me explicit list — "*" + credentials = vuln
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
```

### JWT authentication

JWT = signed token: header.payload.signature. Flow: login → server verify credentials →
JWT issue (expiry ke saath) → client har request me `Authorization: Bearer <jwt>` →
server signature + expiry verify (stateless auth — session store nahi chahiye).

```python
# auth.py — JWT + password hashing (practical pattern)
import os
from datetime import datetime, timedelta, timezone
import jwt                                    # pyjwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

SECRET_KEY = os.environ["JWT_SECRET_KEY"]     # generate: python -c "import secrets; print(secrets.token_hex(32))"
ALGORITHM = "HS256"
TOKEN_TTL_MIN = 30
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer()

def hash_password(pw: str) -> str:
    return pwd_context.hash(pw)

def verify_password(pw: str, hashed: str) -> bool:
    return pwd_context.verify(pw, hashed)

def create_token(user_id: str) -> str:
    payload = {"sub": user_id,
               "exp": datetime.now(timezone.utc) + timedelta(minutes=TOKEN_TTL_MIN)}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)) -> str:
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token")

@app.get("/me")
def me(user_id: str = Depends(current_user)):
    return {"user_id": user_id}
```

Security notes: passwords **hash** hote hain (bcrypt/argon2 — kabhi plaintext/MD5/SHA
na), JWT me sensitive data nahi (payload base64 hai — readable!), secret env var se,
short TTL + refresh pattern (long-lived sessions ke liye).

### Database: SQLAlchemy + Alembic

```python
# database.py — async SQLAlchemy pattern (SQLAlchemy 2.x style)
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase): ...

class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(index=True)
    topic: Mapped[str]

engine = create_async_engine("postgresql+asyncpg://app:pw@localhost/atlas")
SessionMaker = async_sessionmaker(engine, expire_on_commit=False)

async def get_session() -> "AsyncSession":
    async with SessionMaker() as session:
        yield session          # FastAPI DI generator — commit/close lifecycle
```

- **Alembic** migrations: `alembic revision --autogenerate -m "add conversations"` →
  versioned scripts → `alembic upgrade head`. Schema changes reviewable + reversible
  ([DBMS chapter](../databases/dbms-fundamentals.md) migration rules).
- Repository pattern: DB queries ko repository classes me rakho (`ConversationRepo`),
  services unko use karte hain — tests me repo mock hota hai.

### Application factory + layered architecture

```text
app/
├── main.py           # app factory: create_app(settings)
├── core/             # config.py (pydantic-settings), logging.py, security.py
├── routers/          # chat.py, documents.py, health.py  (thin HTTP layer)
├── services/         # chat_service.py, rag_service.py    (business logic)
├── repositories/     # conversation_repo.py               (data access)
├── models/           # pydantic schemas + sqlalchemy tables
└── tests/
```

**App factory pattern** (tests ke liye multiple configs):

```python
def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()          # pydantic-settings: env vars se
    app = FastAPI(title="Atlas", version=settings.version)
    app.include_router(chat_router, prefix="/v1")
    ...
    return app
```

`pydantic-settings` — config as validated model: `Settings(BaseSettings)` fields env se
load hote hain, types validate, `.env` support. Config drift ka elimination.

### Background tasks + logging

```python
from fastapi import BackgroundTasks

@app.post("/documents")
def ingest(doc: DocumentIn, background: BackgroundTasks):
    background.add_task(process_document, doc.id)   # response ke baad chalta hai
    return {"status": "queued", "id": doc.id}
```

Simple async work ke liye theek; heavy/reliable work ke liye task queue (Celery/RQ/
arq) — [system design](../system-design/fundamentals.md) me queuing patterns. Logging:
structured logs + request-id propagation ([observability](../production-ai/reliability-observability.md)).

## 6. Internal working

Middleware ASGI call-stack me wrap hota hai (onion model — request andar, response bahar).
JWT verify = HMAC signature check (stateless) — RS256 (asymmetric) multi-service me
better (sirf auth server ke paas private key). SQLAlchemy async engine event loop ke
sath connection pool manage karta hai.

## 7. Visual explanation

```mermaid
flowchart TD
    C["Client"] --> MW["Middleware chain<br/>(request-id, timing, CORS)"]
    MW --> R["Routers (thin)"]
    R --> D["Dependencies<br/>(auth, session, settings)"]
    D --> S["Services (business logic)"]
    S --> REPO["Repositories (data access)"]
    REPO --> DB[("PostgreSQL")]
    S --> LLM["LLM/vector clients"]
    S --> BG["Background tasks"]
```

**Diagram kya batata hai:** layered architecture — HTTP layer (routers) logic-free,
business logic services me, data access repositories me. Har layer independently
testable.

## 8. Code demonstration — auth round-trip test

```python
# test_auth.py
from fastapi.testclient import TestClient
import sys; sys.path.insert(0, ".")
from main import create_app

app = create_app()
client = TestClient(app)

def test_me_requires_token():
    r = client.get("/me")
    assert r.status_code == 401

def test_me_with_valid_token():
    token = create_token("user-42")
    r = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["user_id"] == "user-42"

def test_me_with_garbage_token():
    r = client.get("/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401
```

## 9. Line-by-line explanation

- Three auth tests = happy path + missing + invalid — **auth regression suite** minimum
  set. Token helper test module se import — test-only signing (real secret env se).
- Factory pattern se test app fresh config ke saath banta hai.

## 10. Execution aur 11. Expected output

```text
tests/test_auth.py::test_me_requires_token PASSED
tests/test_auth.py::test_me_with_valid_token PASSED
tests/test_auth.py::test_me_with_garbage_token PASSED
3 passed
```

## 12. Practical application

- Project 02/08 (Capstone) isi structure par bane hain.
- Team onboarding: structure self-documenting hota hai — routers/services/repo naming
  convention industry-standard hai.

## 13. Common mistakes

- **CORS `allow_origins=["*"]` + credentials** — browser security bypass; explicit
  origins in production.
- **JWT secret hardcode/git commit** — env var only; rotate on suspicion.
- **Long-lived JWT without refresh** — stolen token = long window; TTL short rakho.
- **Sessions manually open/close** — DI generator + context managers use karo.
- **Alembic skip karke schema "manually" manage** — drift + non-reproducible DBs.

## 14. Performance aur security

- **Performance:** connection pool sizing; middleware light rakho (timing/profiling off
  by default in prod); pagination everywhere; Redis cache hot reads.
- **Security:** bcrypt passwords; JWT TTL + rotation; request size limits; dependency
  scanning (pip-audit); secrets env-only ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. App factory + pydantic-settings setup karo — config test likho.
2. Register + login endpoints banao (hash + token) aur full round-trip test likho.
3. SQLAlchemy Conversation model + repo class + CRUD tests (SQLite in-memory se).
4. Request-ID middleware + structured logging implement karo — verify headers.

**Answers:** 3 — `create_async_engine("sqlite+aiosqlite:///:memory:")` dev/tests ke liye
Postgres config prod me. 4 — `X-Request-Id` response header + log lines me same id.

## 16. Interview Questions

**Q1. JWT kaise kaam karta hai? Stateless auth ka fayda?**
*Answer:* Signed token (header.payload.signature) — server signature verify karta hai,
session store nahi chahiye (horizontal scaling friendly). Tradeoff: revocation hard
(short TTL + refresh/blacklist pattern). Kabhi sensitive secrets unencrypted JWT payload me mat rakho kyunki base64 easily decode ho jaata hai — payload sirf signed hai, encrypted nahi.

**Q2. Password storage ka correct approach?**
*Answer:* Adaptive hashing: bcrypt/argon2 (salt built-in, slow by design). Kabhi
plaintext/MD5/SHA-256 alone nahi. Verify constant-time comparison (passlib handles). Work factor / memory cost hardware ke hisaab se tune karo (`~100–250ms` per hash) taaki brute-force infeasible ho par login endpoint bottleneck na bane.

**Q3. Layered architecture kyun?**
*Answer:* Separation of concerns — routers thin (HTTP mapping), services (business
rules), repositories (data). Testability per layer, swap-ability (Postgres→other),
onboarding clarity. Trade-off yeh hai ki trivial CRUD endpoints par thoda boilerplate badhta hai, par AI gateways me mock vs live LLM adapters swap karne me yeh priceless hai.

**Q4. Alembic migrations production me kaise safely?**
*Answer:* Versioned + reviewed migrations, additive-first strategy, backup before
destructive, `alembic upgrade head` in deploy pipeline, rollback plan (downgrade script
tested). Zero-downtime rule: pehle nullable new column add karo, code deploy karo jo dono schemas handle kare, phir backfill karke purana column later migration me drop karo.

## 17. Quick Revision

- Middleware = request pipeline; CORS explicit origins.
- JWT stateless auth; bcrypt passwords; TTL + refresh.
- SQLAlchemy async + Alembic migrations; repository pattern.
- App factory + pydantic-settings + layered folders = production shape.

<div class="atlas-quiz" data-title="Quick Quiz — FastAPI Architecture & Auth">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "Production FastAPI app me route handlers ko thin rakh kar business logic kahan rakhna chahiye?",
      "options": [
        "Global variables me",
        "Service layer me (with repository/DB abstraction aur clean dependency injection)",
        "HTML templates ke andar",
        "`.gitignore` file me"
      ],
      "answer": 1,
      "explain": "Clean architecture me routers HTTP validation/serialization handle karte hain, jabki core business rules service aur repository layers me rehte hain."
    },
    {
      "q": "CORS middleware browser-based frontend aur FastAPI backend ke beech kab zaroori hota hai?",
      "options": [
        "Jab browser ek origin (domain/port) se dusre origin par API requests bhej raha ho",
        "Sirf curl commands chalate waqt",
        "Sirf SQLite file read karte waqt",
        "Jab server-to-server Python script chal rahi ho"
      ],
      "answer": 0,
      "explain": "Same-Origin Policy browsers par apply hoti hai; cross-origin frontend requests allow karne ke liye explicit `allow_origins` configure karna hota hai."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [AI APIs with FastAPI](ai-apis-fastapi.md) — next
- [Reliability](../production-ai/reliability-observability.md) — rate limiting, caching
- [Docker & CI/CD](../devops/docker-cicd.md) — deployment of this structure

## 19. References

- FastAPI security docs — [fastapi.tiangolo.com/tutorial/security](https://fastapi.tiangolo.com/tutorial/security/) (verified 2026-12-18)
- SQLAlchemy 2.x — [docs.sqlalchemy.org](https://docs.sqlalchemy.org/en/20/) (verified 2026-12-18)
- Alembic — [alembic.sqlalchemy.org](https://alembic.sqlalchemy.org/) (verified 2026-12-18)
- pydantic-settings — [docs.pydantic.dev/latest/concepts/pydantic_settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) (verified 2026-12-18)
