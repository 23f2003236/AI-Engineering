---
title: FastAPI with SQLAlchemy & PostgreSQL
description: Repository pattern, async SQLAlchemy 2.0 sessions, Alembic migrations, and transaction boundaries in FastAPI AI services.
tags: [fastapi, databases, sql]
status: evergreen
difficulty: intermediate
---

# 🗄️ FastAPI with SQLAlchemy 2.0 & PostgreSQL

## 1. Problem Pehle
Route handlers ke andar raw `sqlite3` / SQL strings likhne se code untestable aur duplicated ho jaata hai. **SQLAlchemy 2.0 + Dependency Injection + Repository Pattern** database transactions ko clean rakhta hai aur schema changes ko safe migrations (`Alembic`) se manage karta hai.

## 2. Core Architecture
- **Engine & Session Factory:** Per-request DB session via `yield` FastAPI dependency (auto-rollback on exception, close on exit).
- **Repository Layer:** Business service `ConversationRepo` call karti hai — SQL queries route handlers me nahi rehteen.
- **SQLAlchemy 2.0 Style:** `select(Model).where(...)` aur `Mapped[str] = mapped_column(...)` type-safe ORM models.

```mermaid
flowchart LR
    Route["FastAPI Route"] --> DI["Depends(get_db_session)"]
    Route --> Svc["ChatService"]
    Svc --> Repo["MessageRepository"]
    Repo --> DB[("SQLite / PostgreSQL")]
```

## 3. Hands-on Code (Clean Repository + Session Lifecycle)

```python
import sqlite3
from contextlib import contextmanager

@contextmanager
def db_session(path: str = ":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

class MessageRepo:
    def __init__(self, conn):
        self.conn = conn
        self.conn.execute("CREATE TABLE IF NOT EXISTS msgs (id INTEGER PRIMARY KEY, tenant TEXT, body TEXT)")

    def add(self, tenant: str, body: str) -> None:
        self.conn.execute("INSERT INTO msgs (tenant, body) VALUES (?, ?)", (tenant, body))

    def list_by_tenant(self, tenant: str) -> list[str]:
        rows = self.conn.execute("SELECT body FROM msgs WHERE tenant = ?", (tenant,)).fetchall()
        return [r["body"] for r in rows]

if __name__ == "__main__":
    with db_session() as s:
        repo = MessageRepo(s)
        repo.add("t1", "FastAPI + Repository pattern")
        print(repo.list_by_tenant("t1"))
```

## 4. Interview Q&A

**Q1. FastAPI `Depends(get_db)` me `yield` use karne ka kya fayda hai?**
*Answer:* Request start par session create hota hai, handler run hone ke baad `finally` block guaranteed session close (aur error par rollback) karta hai — connection pool leaks nahi hote.

**Q2. Production me `Base.metadata.create_all()` ke bajaye Alembic migrations kyun use karte hain?**
*Answer:* `create_all()` existing tables me naye columns/indexes alter nahi karta; Alembic versioned, reversible `upgrade`/`downgrade` scripts deta hai. `create_all()` sirf missing tables banata hai, schema diff ya constraint updates skip karta hai jisse code aur live DB tables silently desync ho jaate hain.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="FastAPI DB Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "FastAPI DB dependency me exception aane par connection leak rokne ke liye kya pattern use karte hain?",
        "options": ["yield inside try/except/finally session generator", "Global single shared connection without close", "Har query par sleep(1)"],
        "answer": 0,
        "explain": "yield dependency ke finally block me session close guaranteed hota hai even on 500 errors."
      }
    ]
  }
  </script>
</div>

**Related:** [FastAPI Foundations](fastapi-foundations.md) · [FastAPI Advanced](fastapi-advanced.md) · [DBMS Fundamentals](../databases/dbms-fundamentals.md)
