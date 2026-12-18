---
title: AI APIs with FastAPI
colab: notebooks/08_fastapi_client_calls.ipynb
---

# AI APIs with FastAPI — Chat, Streaming, RAG aur Ingestion Endpoints

## 1. Introduction

Yeh chapter backend + AI dono parts ka synthesis hai: LLM gateway, streaming chat, document
ingestion, RAG query, agent execution — **AI system ke standard API patterns**. Yehi
patterns Project 02, 03, 04 aur Capstone ([Part 18](../projects/index.md)) me actual
codebase me implement hote hain.

## 2. Why does this exist?

AI endpoints ki apni problems hain: latency seconds me hoti hai (streaming zaroori),
cost per call hai (rate limiting + budgeting), token usage track karna hai, aur LLM calls
fail hoti hain (graceful degradation chahiye). Generic CRUD patterns yeh solve nahi karte —
AI-specific API engineering chahiye.

## 3. Learning objectives

- Chat completion endpoint (sync) with Pydantic contracts
- **Streaming endpoint** (SSE) with client + server patterns
- Document ingestion endpoint (async processing pattern)
- RAG query endpoint (retrieve → generate → cite)
- Rate limiting + usage logging + graceful fallbacks

## 4. Prerequisites

[FastAPI Advanced](fastapi-advanced.md) + [NVIDIA Chat & Tools](../nvidia-nim/nvidia-chat-streaming-tools.md).

## 5. Conceptual explanation

### Pattern 1 — Chat completion endpoint

```python
# routers/chat.py — thin HTTP layer; business logic service me
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..services.chat_service import ChatService, get_chat_service
from ..core.security import current_user

router = APIRouter(prefix="/v1/chat", tags=["chat"])

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=512, ge=1, le=4096)

class ChatOut(BaseModel):
    reply: str
    model: str
    finish_reason: str
    prompt_tokens: int
    completion_tokens: int

@router.post("", response_model=ChatOut)
async def chat(req: ChatIn,
               user_id: str = Depends(current_user),
               service: ChatService = Depends(get_chat_service)) -> ChatOut:
    try:
        return await service.complete(user_id=user_id, **req.model_dump())
    except LLMRateLimitError as e:
        raise HTTPException(status_code=429, detail=str(e))
    except LLMAuthError as e:
        raise HTTPException(status_code=502, detail="upstream auth problem")  # client ko raw nahi
```

Key decisions: (1) 429 forward + client guidance; (2) upstream 401 ko 502 banana —
**apni keys client ko leak nahi karni**, sirf "provider problem" batana; (3) usage tokens
response me — transparency + client-side budgeting.

### Pattern 2 — Streaming endpoint (SSE)

```python
import json
from fastapi.responses import StreamingResponse

@router.post("/stream")
async def chat_stream(req: ChatIn,
                      user_id: str = Depends(current_user),
                      service: ChatService = Depends(get_chat_service)):
    async def event_gen():
        try:
            async for piece in service.stream(user_id=user_id, **req.model_dump()):
                yield f"data: {json.dumps({'delta': piece})}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
        except LLMRateLimitError:
            yield f"data: {json.dumps({'error': 'rate limited, try again shortly'})}\n\n"
        except Exception:
            yield f"data: {json.dumps({'error': 'internal error'})}\n\n"   # details logs me
    return StreamingResponse(event_gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache",
                                      "X-Accel-Buffering": "no"})
```

Client side (browser ya Python):

```python
import httpx

with httpx.stream("POST", url, json=body, headers=headers, timeout=120) as r:
    for line in r.iter_lines():
        if line.startswith("data: "):
            payload = json.loads(line[6:])
            if payload.get("done"):
                break
            print(payload.get("delta", ""), end="", flush=True)
```

`X-Accel-Buffering: no` — reverse proxy (nginx) ka response buffering off (warna stream
batch me aati hai — classic deployment bug).

### Pattern 3 — Ingestion endpoint (async processing)

```python
@router.post("/documents", status_code=202)
async def ingest(doc: DocumentIn,
                 user_id: str = Depends(current_user),
                 service: IngestService = Depends(get_ingest_service)):
    doc_id = await service.queue_ingestion(user_id=user_id, **doc.model_dump())
    return {"doc_id": doc_id, "status": "queued"}   # 202 Accepted — processing async
```

- **202 Accepted** = "request liya, processing baad me" — LLM/embedding pipelines slow
  hote hain; synchronous response me user ko rokna galat UX + timeout risk.
- Status check endpoint: `GET /documents/{id}` → `processing|ready|failed` —
  polling ya webhook.
- Heavy scale: background worker + queue ([system design](../system-design/fundamentals.md)).

### Pattern 4 — RAG query endpoint

```python
class RagAnswer(BaseModel):
    answer: str
    citations: list[Citation]      # {doc_id, chunk_id, score, snippet}
    retrieval: RetrievalMeta       # latency, top_k, scores

@router.post("/rag/ask", response_model=RagAnswer)
async def rag_ask(req: RagIn, user_id=Depends(current_user),
                  service: RagService = Depends(get_rag_service)) -> RagAnswer:
    return await service.answer(user_id=user_id, question=req.question, top_k=req.top_k)
```

Response design: **answer + citations + retrieval metadata** — grounding verifiable
([RAG chapters](../rag/index.md) me is design ka poora context hai). Citations UI me
source highlight karne ke liye, retrieval meta debugging/eval ke liye.

### Cross-cutting: rate limiting + usage logging

- **Rate limiting** — per-user token bucket (Redis INCR + EXPIRE ya slowapi-style):
  cost protection + abuse prevention.
- **Usage logging** — har LLM call ka (user, model, tokens, cost, latency, request_id)
  DB me → dashboards ([reliability](../production-ai/reliability-observability.md)).
- **Fallbacks** — primary model fail → fallback model ya graceful degradation message
  (engineered honesty).

## 6. Internal working

StreamingResponse async generator use karta hai — har yield ek HTTP chunk; Uvicorn flush
karta hai. Client disconnect case: generator `GeneratorExit` receive karta hai — cleanup
(LLM stream cancel) yahin hota hai. Dependency resolution har request par hoti hai;
auth stateless (JWT) rehti hai.

## 7. Visual explanation

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant API as FastAPI
    participant SVC as ChatService
    participant N as NVIDIA NIM

    FE->>API: POST /v1/chat/stream (JWT)
    API->>SVC: stream(message)
    SVC->>N: POST /chat/completions (stream=true)
    loop har delta
        N-->>SVC: token chunk
        SVC-->>API: yield piece
        API-->>FE: data: {"delta": "..."}
    end
    N-->>SVC: [DONE] + usage
    SVC-->>API: done event
    API-->>FE: data: {"done": true}
```

## 8. Code demonstration — mini AI gateway (mock LLM ke saath testable)

```python
# ai_gateway_demo.py — streaming + rate limit, MockTransport based (koi key nahi chahiye)
import asyncio, json
from collections import defaultdict
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Atlas Mini Gateway")

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)

RATE = {"limit": 3, "window_s": 60}
_hits: dict[str, list[float]] = defaultdict(list)

def rate_limit(user: str) -> None:
    import time
    now = time.time()
    window = [t for t in _hits[user] if now - t < RATE["window_s"]]
    if len(window) >= RATE["limit"]:
        raise HTTPException(429, "rate limit exceeded — thodi der baad try karo")
    window.append(now); _hits[user] = window

@app.post("/v1/chat/stream")
async def chat_stream(req: ChatIn):
    rate_limit(req.message[:20])    # demo key = message prefix (real me user_id)
    async def gen():
        text = f"MOCK: {req.message}"
        for i in range(0, len(text), 4):
            await asyncio.sleep(0.02)               # token cadence simulate
            yield f"data: {json.dumps({'delta': text[i:i+4]})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")

@app.get("/health")
async def health():
    return {"status": "ok"}
```

```python
# test_gateway.py — pytest + TestClient, streaming bhi test hota hai
from fastapi.testclient import TestClient
from ai_gateway_demo import app

client = TestClient(app)

def test_stream_shape():
    r = client.post("/v1/chat/stream", json={"message": "hello atlas"})
    assert r.status_code == 200
    events = [json.loads(l[6:]) for l in r.text.splitlines() if l.startswith("data: ")]
    deltas = "".join(e["delta"] for e in events if "delta" in e)
    assert deltas == "MOCK: hello atlas"
    assert events[-1]["done"] is True

def test_rate_limit_kicks_in():
    for _ in range(3):
        client.post("/v1/chat/stream", json={"message": "abc"})
    r = client.post("/v1/chat/stream", json={"message": "abc"})
    assert r.status_code == 429
```

## 9. Line-by-line explanation

- `rate_limit` — sliding window counter (demo); production me Redis-based distributed
  limiter ([reliability chapter](../production-ai/reliability-observability.md)).
- `await asyncio.sleep(0.02)` — event loop ko control deta hai (async discipline) +
  realistic token pacing.
- Streaming test: events parse karke **reconstructed text** assert — format regression
  guard (`data: ` shape, `done` terminator).
- Rate-limit test — 429 behaviour contract hai; client implementation isi pe depend karti hai.

## 10. Execution aur 11. Expected output

```text
tests/test_gateway.py::test_stream_shape PASSED
tests/test_gateway.py::test_rate_limit_kicks_in PASSED
2 passed
```

Server chala ke `/docs` se bhi interactive test kar sakte ho (streaming responses
Swagger UI me render hote hain).

## 12. Practical application

- **Project 02** — full gateway: yeh patterns + NVIDIA real transport + Docker.
- **Project 03/04** — ingestion + RAG endpoints isi shape me.
- **Capstone** — sab patterns + auth + rate limiting + evaluation endpoints.

## 13. Common mistakes

- **LLM call sync `def` me** — threadpool starvation at scale; async client chain.
- **Proxy buffering ignore** — nginx default buffering streaming ko todta hai; header
  set karo.
- **Upstream errors raw forward** — keys/stack traces leak; sanitise + map status codes.
- **Rate limit in-process only** — multi-worker deployment me per-worker limits;
  distributed store (Redis) chahiye.
- **202 vs 200 confusion** — queued work 202; sync result 200.

## 14. Performance aur security

- **Performance:** async end-to-end; streaming; response models slim; uvicorn workers;
  LLM client reuse (connection pooling); caching identical prompts (jab safe).
- **Security:** auth on har AI endpoint; input max_length; per-user rate limit; secrets
  server-only; tool/RAG content sanitisation ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. `ai_gateway_demo.py` extend karo: `temperature` param + response me usage mock.
2. Real NVIDIA transport se streaming gateway banao (env config + httpx async stream).
3. Ingestion endpoint + status polling pattern implement karo (in-memory queue demo).
4. Redis-free distributed-ready rate limiter interface design karo (Protocol) —
   in-memory impl + test.

**Answers:** 2 — `httpx.AsyncClient().stream("POST", ...)` + `aiter_lines`;
[async chapter](../python/async-concurrency.md) patterns. 4 — Protocol + injection se
Redis impl later swap.

## 16. Interview Questions

**Q1. Streaming LLM endpoint design me kya important hai?**
*Answer:* SSE format contract (`data:` events + terminator), async generator + cleanup on
disconnect, proxy buffering headers, mid-stream error events (partial content already
sent), aur timeout/idle handling.

**Q2. Rate limiting kaise design karte ho AI API me?**
*Answer:* Per-user sliding window/token bucket in Redis (distributed), limits on
requests + tokens (cost), 429 + Retry-After response, priority tiers. LLM-specific:
token budget tracking per user/day. Multi-worker uvicorn/K8s deployments me process-local dict limiter fail hota hai — Redis Lua atomic counters workers ke beech shared enforcement dete hain.

**Q3. Ingestion async kyun? Status kaise track hota hai?**
*Answer:* Embedding/LLM processing slow hai — sync request timeout + poor UX. Pattern:
202 + job id + status endpoint (processing/ready/failed) ya webhooks; durable queue for
reliability at scale.

**Q4. Upstream LLM errors ko client ko kaise expose karte ho?**
*Answer:* Map status codes (429→429, auth/config→502), sanitise detail (no keys/stacks),
retry guidance, correlation request_id, aur fallback response jab ho to. Kabhi upstream provider ka raw exception ya `Authorization` debug dump response body me forward mat karo — client ko safe code + tracing ID kaafi hai.

## 17. Quick Revision

- Thin routers + services; validated Pydantic contracts; 429/502 mapping.
- SSE streaming: async gen + `data:` protocol + no-buffer headers + disconnect cleanup.
- Ingestion: 202 + status polling; RAG: answer + citations + meta.
- Rate limit (Redis) + usage logs + graceful fallbacks = AI gateway discipline.

<div class="atlas-quiz" data-title="Quick Quiz — AI APIs with FastAPI">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "FastAPI me LLM token streaming endpoint expose karne ke liye kaunsi response class use hoti hai?",
      "options": [
        "RedirectResponse",
        "StreamingResponse (`text/event-stream` / async generator ke saath)",
        "FileResponse",
        "PlainTextResponse with sleep"
      ],
      "answer": 1,
      "explain": "`StreamingResponse` async generator se yield hone wale Server-Sent Events (SSE) chunks ko client tak incrementally bhejta hai."
    },
    {
      "q": "Slow PDF ingestion ya embedding generation jobs ko chat request thread se alag kaise handle karna chahiye?",
      "options": [
        "Har request par server restart karke",
        "Async job queue / BackgroundTasks / worker (jaise Celery/ARQ + status endpoint) use karke",
        "Pydantic schema hata kar",
        "Synchronous `time.sleep(300)` inside route"
      ],
      "answer": 1,
      "explain": "Heavy ingestion tasks asynchronous workers/queues ko offload karne se API worker threads block nahi hote aur timeouts avoid hote hain."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [Reliability & Observability](../production-ai/reliability-observability.md)
- [RAG Evaluation & Production](../rag/evaluation-production.md)
- [Projects](../projects/index.md) — codebases

## 19. References

- FastAPI StreamingResponse — [fastapi.tiangolo.com/advanced/custom-response](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse) (verified 2026-12-18)
- SSE spec — [developer.mozilla.org/en-US/docs/Web/API/Server-sent_events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events) (verified 2026-12-18)
- slowapi (rate limiting) — [github.com/laurents/slowapi](https://github.com/laurents/slowapi) (verified 2026-12-18)
