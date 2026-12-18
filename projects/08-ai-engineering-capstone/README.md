# Project 08 — AI Engineering Capstone

Complete **Multi-Tenant AI Knowledge Assistant** uniting the entire AI Engineering Atlas curriculum: **FastAPI** + **API-key Auth & Tenant Isolation** + **Sliding-Window Rate Limiting** + **Hybrid RAG (BM25 + Dense + RRF)** + **LangGraph Orchestration** + **MCP 2.x Tool Calls** + **NVIDIA NIM / Mock Mode** + **Offline Eval & Metrics** + **Docker / Compose**.

## Architecture

```mermaid
flowchart LR
    Client["Client + X-API-Key"] --> MW["Middleware\n(X-Request-ID + Latency)"]
    MW --> Auth["ApiKeyAuthenticator\n+ RateLimiter (429)"]
    Auth --> Cache["Tenant Answer Cache"]
    Cache -->|"miss"| Graph["LangGraph Workflow"]
    Graph --> RAG["TenantRAGStore\n(SQLite + BM25 + Dense + RRF)"]
    Graph -->|"runbook / stats"| MCP["MCPServer + Client\n(lookup_runbook, kb_stats)"]
    Graph --> LLM["MockLLM / NvidiaChatLLM"]
    LLM --> Resp["Grounded Answer + Citations"]
```

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects\08-ai-engineering-capstone
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest
    $env:PYTHONPATH = "src"
    $env:ATLAS_MOCK = "1"
    python -m atlas_capstone demo
    uvicorn atlas_capstone.api:create_app --factory --port 8000
    ```

=== "Linux / Bash"

    ```bash
    cd projects/08-ai-engineering-capstone
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    PYTHONPATH=src ATLAS_MOCK=1 python -m atlas_capstone demo
    PYTHONPATH=src ATLAS_MOCK=1 uvicorn atlas_capstone.api:create_app --factory --port 8000
    ```

## Docker & Production Deployment

```bash
cd projects/08-ai-engineering-capstone
docker compose up --build
```

- Single-node mode uses SQLite + in-process LRU cache & sliding-window rate limiter.
- Multi-worker production mode replaces `TenantRAGStore` and `SlidingWindowRateLimiter` with the `postgres` (`pgvector`) and `redis` services defined in `docker-compose.yml`.

## Sample input & expected output

```text
POST /v1/ask  (Header: X-API-Key: dev-tenant-a)
{"question": "What does the outage runbook say?"}
->
{"grounded": true, "steps": ["retrieve", "mcp_tool", "generate"], "answer": "P1 Runbook: Check /healthz... [1]"}
```

## Security & Troubleshooting

- **Tenant isolation:** Every SQL query filters by `tenant_id` derived from the verified API key — never trust a client-supplied `tenant_id` in the body.
- **401 / 429 errors:** Verify `X-API-Key` matches `ATLAS_API_KEYS` and stay within `ATLAS_RATE_LIMIT_PER_MIN`.
- **Possible improvements:** Swap SQLite vectors for `pgvector`, plug Redis rate limiting, and stream tokens via SSE.
