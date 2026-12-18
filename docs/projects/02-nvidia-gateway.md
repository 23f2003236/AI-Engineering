---
title: Project 02 — NVIDIA LLM API Gateway
tags: [projects, nvidia, fastapi]
status: evergreen
difficulty: intermediate
---

# 🛠️ Project 02 Walkthrough — FastAPI NVIDIA LLM Gateway

**Folder:** `projects/02-fastapi-nvidia-llm/` · **Tests:** `9 passed` (+ live NVIDIA verified 2026-12-18)

## Architecture & File Tour

```mermaid
flowchart LR
    Client["Client / Curl"] --> API["main.py (/v1/chat, /v1/chat/stream SSE)"]
    API --> Res["resilience.py (retry + exponential backoff)"]
    Res --> Port{"ATLAS_MOCK?"}
    Port -->|"1"| Mock["MockTransport"]
    Port -->|"0"| Real["RealTransport (NVIDIA NIM)"]
```

- `src/app/config.py` — strict env loading (`NVIDIA_API_KEY`, `NVIDIA_BASE_URL`, `NVIDIA_MODEL`).
- `src/app/transport.py` — swappable `MockTransport` and `httpx` NVIDIA NIM client.
- `src/app/resilience.py` — retries `429`/`5xx`/timeouts; fails fast on `401`/`403`.

## Run Locally

=== "Windows PowerShell"
    ```powershell
    cd projects\02-fastapi-nvidia-llm
    pytest -v
    $env:ATLAS_MOCK="1"; $env:PYTHONPATH="src"
    uvicorn app.main:create_app --factory --port 8000
    ```

=== "Linux / Bash"
    ```bash
    cd projects/02-fastapi-nvidia-llm
    pytest -v
    PYTHONPATH=src ATLAS_MOCK=1 uvicorn app.main:create_app --factory --port 8000
    ```

## Copyable Resume Bullet
- *Engineered a FastAPI LLM gateway supporting OpenAI-compatible NVIDIA NIM chat and SSE token streaming, typed error taxonomy (`401` fail-fast vs `429`/`5xx` exponential backoff), and deterministic CI-safe `MockTransport` tests.*

## Interview Q&A
**Q1. `401` aur `429` status codes par retry logic alag kyun honi chahiye?**
*Answer:* `401` invalid key/auth hai jo retry karne par hamesha fail hoga; `429` transient rate limit hai jahan `Retry-After` + jittered backoff recover karta hai.

**Related:** [Projects Catalog](index.md) · [AI APIs with FastAPI](../fastapi/ai-apis-fastapi.md)
