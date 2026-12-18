# Project 02 — NVIDIA LLM API Gateway (FastAPI)

Production-shape FastAPI gateway jo NVIDIA hosted NIM models ko expose karta hai —
**mock mode ke saath**, taaki bina API key ke bhi chalao aur test karo.

## Architecture

```text
src/app/
├── config.py       # env-based config (NVIDIA_API_KEY/BASE_URL/MODEL, ATLAS_MOCK)
├── transport.py    # ChatTransport protocol: RealTransport (httpx) + MockTransport
├── resilience.py   # retry with exponential backoff + jitter (transient-only)
└── main.py         # FastAPI app: /health, /v1/chat, /v1/chat/stream (SSE)
```

```mermaid
flowchart LR
    C["Client"] --> API["FastAPI gateway"]
    API --> R["resilience: retry/backoff"]
    R --> T{"ATLAS_MOCK?"}
    T -->|"1"| MOCK["MockTransport<br/>(no network)"]
    T -->|"0"| REAL["RealTransport<br/>→ integrate.api.nvidia.com/v1"]
```

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects\02-fastapi-nvidia-llm
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest -v                          # mocked tests — no key needed
    $env:ATLAS_MOCK = "1"
    uvicorn app.main:app --reload      # mock mode → http://127.0.0.1:8000/docs
    ```

=== "Linux / Bash"

    ```bash
    cd projects/02-fastapi-nvidia-llm
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest -v                          # mocked tests — no key needed
    ATLAS_MOCK=1 uvicorn app.main:app --reload
    ```

## Mock mode demo (no API key)

```bash
ATLAS_MOCK=1 uvicorn app.main:app --port 8000 &
curl -s -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "RAG kya hai?"}'
# {"reply":"MOCK-ANSWER: RAG kya hai?","model":"mock-model","finish_reason":"stop",
#  "prompt_tokens":12,"completion_tokens":9}
```

## Real mode (apni key ke saath)

1. `.env.example` ko `.env` me copy karo (git-ignored hai — verify: `git check-ignore .env`).
2. [build.nvidia.com](https://build.nvidia.com/) se `nvapi-...` key + current model ID
   (catalog page se VERIFY karke) bharo.
3. `ATLAS_MOCK=0 uvicorn app.main:app --reload` → real streaming/chat.

## Environment contract

| Variable | Default | Notes |
|---|---|---|
| `NVIDIA_API_KEY` | — (required in real mode) | never hardcode |
| `NVIDIA_BASE_URL` | `https://integrate.api.nvidia.com/v1` | verified 2026-12-18 |
| `NVIDIA_MODEL` | — (required in real mode) | catalog se verify karo |
| `ATLAS_MOCK` | `0` | `1` = no network, deterministic |

## Tests

- `tests/test_chat.py` — non-streaming endpoint, validation errors (422), rate-limit
  mapping (429), auth-mapping (502 upstream).
- `tests/test_stream.py` — SSE event shape, reconstructed deltas, terminator, partial
  line safety.

**Test results (recorded 2026-12-18):** executed locally — all passed (exact counts in
root PROJECT_STATUS.md).

## Troubleshooting

- **401 in real mode** → key invalid/wrong type (hosted API key vs NGC key different
  hote hain). Retry mat karo — config fix karo.
- **404/400 model error** → `NVIDIA_MODEL` catalog me exist nahi karta — fresh verify
  karo ([Part 07](../../docs/nvidia-nim/nvidia-setup.md)).
- **429** → rate limit — gateway retry karega; zyada ho to concurrency kam karo.
- **Stream achanak saath me aati hai** → reverse proxy buffering — `X-Accel-Buffering: no`
  header already set hai; nginx side check karo.

## Security notes

- Keys sirf env/.env se (`.env` git-ignored). Real transport error payloads client ko
  raw forward **nahi** karta (sanitised 502/429 mapping).
- `max_length` input validation — cost/injection surface control.

## Possible improvements

- Redis-backed distributed rate limiting + usage persistence
- JWT auth per user (pattern: [FastAPI advanced](../../docs/fastapi/fastapi-advanced.md))
- Structured output endpoint with schema validation
- Dockerfile + compose stack (pattern: [Docker & CI/CD](../../docs/devops/docker-cicd.md))
