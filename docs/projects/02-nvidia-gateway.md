---
title: Project 02 — NVIDIA LLM API Gateway
description: Production-grade FastAPI LLM gateway walkthrough with RealTransport/MockTransport protocol, exponential backoff retries, SSE token streaming, and rate limiting.
tags: [projects, nvidia, fastapi]
status: evergreen
difficulty: intermediate
colab: notebooks/08_fastapi_client_calls.ipynb
---

# 🛠️ Project 02 Walkthrough — FastAPI NVIDIA LLM Gateway

**Folder:** [`projects/02-fastapi-nvidia-llm/`](https://github.com/23f2003236/AI-Engineering/tree/main/projects/02-fastapi-nvidia-llm) · **Companion Notebook:** [Open in Colab](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/08_fastapi_client_calls.ipynb) ([Source](https://github.com/23f2003236/AI-Engineering/blob/main/notebooks/08_fastapi_client_calls.ipynb))

## 1. Problem & Business Value

Direct frontend ya microservice code se har jagah raw LLM APIs call karna teen major problems laata hai:
1. **Tight provider lock-in & zero offline testability:** Agar tests real NVIDIA/OpenAI endpoints hit karein to CI flaky, slow, aur mehenga ho jaata hai.
2. **Naive error retries:** `401 Invalid API Key` par retry karne se latency aur badhti hai aur account lock ho sakta hai, jabki transient `429` / `503` par bina jitter retry kiye request crash ho jaati hai.
3. **Buffered streaming delays:** Nginx ya reverse proxies default response buffer karti hain, jisse SSE chat stream ek saath dump hoti hai instead of word-by-word token delivery.

Project 02 ek centralized **FastAPI LLM Gateway** banata hai (`/health`, `/v1/chat`, `/v1/chat/stream`) jo `ChatTransport` protocol ke peeche `RealTransport` (NVIDIA NIM) aur `MockTransport` (CI-safe offline) swap karta hai, strict Pydantic bounds enforce karta hai, transient failures retry karta hai, aur upstream raw secrets/errors client ko kabhi leak nahi karta.

## 2. Architecture Diagram

```mermaid
flowchart LR
    Client["Client / Curl / UI"] --> Rate["_check_rate (20 req / 60s)"]
    Rate -->|"429 local"| Err429["HTTP 429"]
    Rate --> API["FastAPI Routes (/v1/chat, /v1/chat/stream)"]
    API --> Res["chat_with_retry()<br/>Exponential Backoff + Jitter"]
    Res -->|"401/403"| FailFast["502 Sanitized Auth Error (no retry)"]
    Res -->|"429/5xx"| Retry["Retry up to max_retries"]
    Res --> Port{"ATLAS_MOCK?"}
    Port -->|"1"| Mock["MockTransport<br/>(deterministic, 0 network)"]
    Port -->|"0"| Real["RealTransport (httpx.Client)<br/>integrate.api.nvidia.com/v1"]
    API -->|"X-Accel-Buffering: no"| SSE["text/event-stream deltas + [done]"]
```

## 3. Tech Choices & Why

| Decision | Choice Made | Why Not Alternatives? |
|---|---|---|
| **Web Framework** | FastAPI + Pydantic v2 | Automatic OpenAPI docs, `StreamingResponse` SSE support, aur request validation (`min_length=1, max_length=8000`) declarative schema me milta hai. |
| **HTTP Client** | `httpx.Client` (OpenAI-compatible REST) | Vendor SDK wrapper ke bajaye direct `httpx` explicit connect/read timeouts (`connect=10.0, read=60.0`), response status inspection (`Retry-After`), aur clean SSE line buffering deta hai. |
| **Dependency Inversion** | `ChatTransport` `Protocol` | Concrete class inheritance ki jagah structural typing se `MockTransport` aur `RealTransport` 100% decoupled rehte hain. |
| **Config Strategy** | `GatewayConfig.from_env()` fail-fast | `ATLAS_MOCK=0` par agar `NVIDIA_API_KEY` ya `NVIDIA_MODEL` missing ho to startup par hi clear Hinglish error deta hai — runtime par blank 401 nahi. |

## 4. Folder Tour

- [`pyproject.toml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/02-fastapi-nvidia-llm/pyproject.toml) — `fastapi`, `httpx`, `pydantic`, `uvicorn` dependencies.
- [`.env.example`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/02-fastapi-nvidia-llm/.env.example) — template for `NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `NVIDIA_MODEL`, `ATLAS_MOCK`.
- `src/app/config.py` — strict environment loader preventing hardcoded credentials.
- `src/app/transport.py` — typed exceptions (`LLMAuthError`, `LLMRateLimitError`, `LLMServerError`), `RealTransport`, and `MockTransport`.
- `src/app/resilience.py` — `chat_with_retry()` handling transient vs permanent errors.
- `src/app/main.py` — FastAPI factory, lifespan cleanup, rate limiter, `/v1/chat`, and `/v1/chat/stream`.
- `tests/` — `test_chat.py` and `test_stream.py`.

## 5. Step-by-Step Build with Real Code

### Step 1: Fail-Fast Configuration
Config layer decide karta hai ki gateway offline mock chalega ya live NVIDIA hosted endpoint hit karega. Notice kaise empty key par turant readable `RuntimeError` raise hota hai:

```python
--8<-- "projects/02-fastapi-nvidia-llm/src/app/config.py:8:40"
```

### Step 2: Typed Error Taxonomy & SSE Line Buffer
HTTP errors ko domain exceptions me translate karne se retry layer ko raw `httpx` details jaanne ki zaroorat nahi padti. `RealTransport.stream()` chunked TCP packets ko newline buffer par parse karta hai taaki partial JSON lines drop na hon:

```python
--8<-- "projects/02-fastapi-nvidia-llm/src/app/transport.py:11:89"
```

### Step 3: Exponential Backoff with Jitter
`resilience.py` sirf `_TRANSIENT` errors (`LLMRateLimitError`, `LLMServerError`, `TimeoutError`) retry karta hai aur `LLMAuthError` turant bubble up karta hai. `Retry-After` header aur random 30% jitter thundering herd rokta hai:

```python
--8<-- "projects/02-fastapi-nvidia-llm/src/app/resilience.py:10:32"
```

### Step 4: FastAPI Routes, Error Sanitization & Proxy Headers
Notice `/v1/chat/stream` par `X-Accel-Buffering: no` aur `Cache-Control: no-cache` headers — bina iske Nginx SSE tokens ko buffer karke stream tod deta hai:

```python
--8<-- "projects/02-fastapi-nvidia-llm/src/app/main.py:70:121"
```

## 6. How to Run (Mock & Live Mode)

=== "Windows PowerShell (Mock + Live)"
    ```powershell
    cd projects\02-fastapi-nvidia-llm
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"

    # 1) Offline Mock Mode (no API key required)
    $env:ATLAS_MOCK = "1"; $env:PYTHONPATH = "src"
    uvicorn app.main:create_app --factory --port 8000

    # Test chat & SSE stream in another terminal:
    curl.exe -s -X POST http://127.0.0.1:8000/v1/chat -H "Content-Type: application/json" -d "{\"message\":\"RAG kya hai?\"}"
    curl.exe -N -X POST http://127.0.0.1:8000/v1/chat/stream -H "Content-Type: application/json" -d "{\"message\":\"Hello SSE\"}"

    # 2) Live Mode (NVIDIA NIM — verify model ID at build.nvidia.com)
    $env:ATLAS_MOCK = "0"
    $env:NVIDIA_API_KEY = "nvapi-..."
    $env:NVIDIA_MODEL = "nvidia/nemotron-3.5-bolt-e4b"
    uvicorn app.main:create_app --factory --port 8000
    ```

=== "Linux / Bash (Mock + Live)"
    ```bash
    cd projects/02-fastapi-nvidia-llm
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    PYTHONPATH=src ATLAS_MOCK=1 uvicorn app.main:create_app --factory --port 8000

    # Test SSE streaming:
    curl -N -X POST http://127.0.0.1:8000/v1/chat/stream \
      -H "Content-Type: application/json" \
      -d '{"message":"Hello SSE"}'

    # 2) Live Mode (NVIDIA NIM)
    PYTHONPATH=src ATLAS_MOCK=0 NVIDIA_API_KEY="nvapi-..." \
      NVIDIA_MODEL="nvidia/nemotron-3.5-bolt-e4b" \
      uvicorn app.main:create_app --factory --port 8000
    ```

### Demo Screenshot / Recording Placeholder

Gateway startup + SSE token streaming record karne ke liye command:

```bash
asciinema rec p02-sse-demo.cast -c "curl -N -X POST http://127.0.0.1:8000/v1/chat/stream -H 'Content-Type: application/json' -d '{\"message\":\"Explain SSE streaming\"}'"
# Convert to GIF: agg p02-sse-demo.cast docs/assets/p02-demo.gif
```

## 7. Test Evidence

Actual `pytest` output on `projects/02-fastapi-nvidia-llm`:

```text
$ pytest -c projects/02-fastapi-nvidia-llm/pyproject.toml projects/02-fastapi-nvidia-llm/tests --cov=app -ra --no-header
.................s                                                       [100%]
TOTAL                                                    200      7    96%
Required test coverage of 80% reached. Total coverage: 96.50%
17 passed, 1 skipped in 17.74s
```

*(Note: 1 `@pytest.mark.live` smoke test skips unless `NVIDIA_API_KEY` is set; live chat + SSE stream with empty-`choices[]` usage frame verified on NVIDIA NIM 2026-12-18.)*

Tests verify `/health`, mock `/v1/chat`, Pydantic `422` boundaries (empty string, `temperature=99`, `8001` chars), retry recovery on `MockTransport(fail_first_n=1)`, SSE delta reconstruction, `X-Accel-Buffering: no`, aur local 429 rate limiting.

## 8. Failure Modes & Defensive Handling

1. **Upstream `401`/`403` (bad/expired key):** `RealTransport` `LLMAuthError` raise karta hai; `chat_with_retry()` zero retries karta hai; `/v1/chat` client ko clean `502` deta hai bina key expose kiye.
2. **Upstream `429` burst:** `LLMRateLimitError` `Retry-After` header extract karta hai; `chat_with_retry()` jittered backoff wait karta hai aur exhaust hone par HTTP `429` pass karta hai.
3. **Partial SSE chunk boundaries:** `RealTransport.stream()` incomplete TCP chunk ko `buffer` me hold karta hai jab tak `\n` na mile, aur malformed JSON events gracefully skip karta hai.
4. **Abusive prompt payload (>8000 chars):** Pydantic `Field(max_length=8000)` request handler tak pahunchne se pehle `422` reject kar deta hai.

## 9. What Changes at 100x Scale

- **Rate Limiter:** In-process `_hits` dict single worker tak limited hai; 100x scale with 8 Uvicorn/K8s workers par **Redis Lua sliding-window ZSET** use karo (atomic per-key enforcement).
- **Async HTTP Client:** High concurrency (1,000+ simultaneous SSE streams) par sync `httpx.Client` + sync `time.sleep` worker threads block karega; `httpx.AsyncClient` + `asyncio.sleep` par shift karo.
- **Multi-provider Fallback & Circuit Breaker:** Agar primary NIM endpoint 5xx spike de to circuit breaker open karke secondary model ya local vLLM/Ollama backend par route karo.

## 10. Cost & Latency Notes

- **Mock latency:** `< 2 ms` per request.
- **Live TTFT:** NVIDIA NIM par streaming (`/v1/chat/stream`) user ko perceived latency ~150–400 ms TTFT par dikhata hai instead of 3–5 seconds wait.
- **Retry budget:** `max_retries=3` with exponential backoff (`0.05s → 0.10s`) bounds tail latency while recovering transient 429 hiccups; `max_tokens` cap (4096) accidental runaway bills rokta hai.

## 11. Interview Questions & Model Answers

**Q1. HTTP `401` aur `429` errors ke liye retry strategy alag kyun honi chahiye?**
*Answer:* `401` authentication failure permanent config bug hai — retry karne se sirf latency badhti hai aur provider security blocks trigger ho sakte hain, isliye fail-fast zaroori hai. `429` transient rate limit hai jo `Retry-After` wait aur randomized jitter ke baad succeed ho sakta hai.

**Q2. Exponential backoff me random jitter add karna kyun zaroori hai?**
*Answer:* Agar 500 concurrent clients ek saath rate-limit hon aur sab exact 1.0s, 2.0s, 4.0s par retry karein to woh synchronized spikes (thundering herd) banakar upstream ko dubara crash kar denge. Random jitter retries ko time window me spread karta hai.

**Q3. FastAPI SSE endpoint me `X-Accel-Buffering: no` header kyun bhejte hain?**
*Answer:* Production me FastAPI ke aage Nginx ya CDN proxy hota hai jo throughput optimize karne ke liye response bytes buffer karta hai. `X-Accel-Buffering: no` proxy ko batata hai ki har `data: ...\n\n` chunk turant client browser ko flush kare.

**Q4. `RealTransport` vs `MockTransport` abstraction testability ko kaise improve karti hai?**
*Answer:* Dono classes same `ChatTransport` `Protocol` (`chat()` and `stream()`) implement karti hain. Tests aur CI bina network calls ya API keys kharch kiye complete FastAPI middleware, Pydantic validation, retry loops, aur SSE parsing verify kar sakte hain.

**Q5. `create_app()` me `httpx.Client` lifespan cleanup kyun important hai?**
*Answer:* Har `httpx.Client` open TCP connection pool hold karta hai. FastAPI `lifespan` yield ke baad `transport._client.close()` call karne se graceful shutdown par sockets cleanly close hote hain aur file-descriptor leaks nahi hote.

## 12. Truthful Resume Bullets

- *Engineered a FastAPI LLM Gateway (`RealTransport` + `MockTransport` via `ChatTransport` protocol) supporting OpenAI-compatible NVIDIA NIM chat and real-time `text/event-stream` SSE streaming.*
- *Implemented transient-only retry resilience (`429`/`5xx`/timeout with `Retry-After` and jittered exponential backoff), fail-fast `401/403` sanitization, and sliding-window request rate limiting.*
- *Verified endpoint validation, SSE delta parsing, and rate-limit enforcement via offline deterministic `pytest` suites using FastAPI `TestClient`.*

## 13. Common Mistakes

- `create_app()` import time par hi crash kar dena jab env vars set na hon (`_default_app()` wrapper use karke friendly stderr message dena clean pattern hai).
- Streaming endpoint me generator ke andar exceptions handle na karna (response headers 200 bhejne ke baad exception aane par structured JSON `{"error": ...}` SSE event yield karna chahiye).
- Rate limiter key ke roop me unbounded user message rakhna instead of API key / client IP hash.

## 14. Exercises — Extend It Yourself

1. **Async refactor:** `RealTransport` aur `chat_with_retry` ko `httpx.AsyncClient` + `asyncio.sleep` par convert karo aur concurrent requests benchmark karo.
2. **Auth middleware:** `X-API-Key` header check add karo (`hmac.compare_digest`) aur rate limiter ko `req.message[:32]` ke bajaye verified caller identity par key karo.
3. **Request-ID tracing:** Har response me `X-Request-ID` header inject karo aur structured JSON latency logs print karo.

## 15. Interactive Quiz

<div class="atlas-quiz" data-title="Project 02 Gateway Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Inme se kaunse status code par retry BILKUL nahi karna chahiye?",
        "options": ["401 Unauthorized", "429 Too Many Requests", "503 Service Unavailable"],
        "answer": 0,
        "explain": "401/403 config/auth problems hain; retries fail hi honge."
      },
      {
        "q": "Nginx ke peeche SSE token streaming chunked delay hone par kaunsa header help karta hai?",
        "options": ["X-Accel-Buffering: no", "Accept-Encoding: gzip", "Connection: close"],
        "answer": 0,
        "explain": "X-Accel-Buffering: no reverse proxy buffering disable karta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Projects Catalog](index.md) · [AI APIs with FastAPI](../fastapi/ai-apis-fastapi.md) · [NVIDIA Setup](../nvidia-nim/nvidia-setup.md)
