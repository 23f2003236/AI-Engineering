# Project 03 — Document RAG Assistant

Ek complete, runnable **document question-answering (RAG)** system:
documents ingest karo → chunks banao → embeddings store karo → relevant context
retrieve karo → **citations ke saath** grounded answer lo.

Sab kuch **mock mode** me bina API key, bina internet, bina paid vector DB ke chalta
hai (deterministic local embeddings + extractive mock LLM). Wahi code
`ATLAS_MOCK=0` karte hi NVIDIA hosted models ke saath kaam karta hai — sirf
embedder aur LLM swap hote hain.

## Kya-kya seekhoge (aur code me kahan hai)

| Concept | File | Interview me kya poochha jaata hai |
|---|---|---|
| Recursive chunking + overlap | `src/doc_rag/chunking.py` | "Chunk size/overlap kaise choose karte ho? Metadata kyun rakhte ho?" |
| Document parsing (txt/md/csv/json/html, optional PDF) | `src/doc_rag/ingest.py` | "PDF/OCR/HTML jaise formats handle kaise karoge?" |
| Embeddings (hashing vs real model) | `src/doc_rag/embeddings.py` | "Embedding kya hai? Cosine similarity? Normalisation kyun?" |
| Vector store with metadata filters | `src/doc_rag/store.py` | "Vector DB vs SQLite? Top-k, filters, tenant isolation?" |
| Grounded prompting + citations | `src/doc_rag/llm.py` | "Hallucination kaise rokoge? Citation kaise enforce karoge?" |
| RAG pipeline + FastAPI + CLI | `src/doc_rag/pipeline.py`, `api.py`, `cli.py` | "End-to-end RAG design?" |

## Architecture

```mermaid
flowchart LR
    subgraph Ingest["Ingest (offline, write path)"]
        F["Files / Upload / JSON"] --> P["parse + clean<br/>(ingest.py)"]
        P --> C["recursive chunks<br/>+ overlap (chunking.py)"]
        C --> E["Embedder<br/>HashingEmbedder | NvidiaEmbedder"]
        E --> S[("SQLiteVectorStore<br/>documents + chunks + float32 BLOBs")]
    end
    subgraph Ask["Ask (online, read path)"]
        Q["Question"] --> QE["embed_query"]
        QE --> R["cosine top-k search<br/>+ tenant / metadata filter"]
        S --> R
        R --> PR["prompt with numbered<br/>[1]..[k] context blocks"]
        PR --> L["LLM<br/>MockLLM | NvidiaChatLLM"]
        L --> A["Answer + citations[]"]
    end
```

Kya ho raha hai:

- **Write path** ek baar chalta hai per document; same content dobara ingest karne par
  `unchanged` return hota hai (content hash check), badla content ho to `version`
  badhta hai aur chunks replace hote hain.
- **Read path** har question par chalta hai: query embed → top-k chunks (cosine) →
  numbered context blocks → LLM → answer me `[n]` citations + API response me
  `citations[]` array (title, source, chunk seq, score, snippet).
- **Tenant isolation** simple header `X-Tenant-Id` se: har document/chunk us tenant
  ka tag rakhta hai aur retrieval usi tenant ke chunks search karta hai.
- **Provider errors** typed hain (`errors.py`): 401/403 → `AuthError` (retry mat karo),
  429 → `RateLimitError` (Retry-After ke saath), 5xx/4xx → `UpstreamError`,
  timeout → `ProviderTimeoutError`.

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects\03-document-rag
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"        # PDF chahiye to: pip install -e ".[dev,pdf]"
    pytest                          # 51 tests, mock mode, no key
    $env:PYTHONPATH = "src"
    $env:ATLAS_MOCK = "1"
    $env:ATLAS_DB_PATH = "atlas_rag.db"
    python -m doc_rag ingest sample_docs
    python -m doc_rag ask "How many days of sick leave do employees get?"
    uvicorn doc_rag.api:create_app --factory --port 8000
    ```

=== "Linux / Bash"

    ```bash
    cd projects/03-document-rag
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"        # PDF chahiye to: pip install -e ".[dev,pdf]"
    pytest                          # 51 tests, mock mode, no key
    export PYTHONPATH=src
    export ATLAS_MOCK=1
    export ATLAS_DB_PATH=atlas_rag.db
    python -m doc_rag ingest sample_docs
    python -m doc_rag ask "How many days of sick leave do employees get?"
    uvicorn doc_rag.api:create_app --factory --port 8000
    ```

> `pip install -e .` apne aap `doc-rag` command bhi install karta hai — `PYTHONPATH`
> sirf tab chahiye jab bina install ke `python -m doc_rag` chala rahe ho.

## Verified mock-mode output (2026-12-18)

```
$ python -m doc_rag ingest sample_docs
[created  ] leave-policy.md -> doc_c184ad17fde5 (2 chunks, v1)
[created  ] onboarding-faq.txt -> doc_e1f5187208eb (2 chunks, v1)
[created  ] services.csv -> doc_9e9e4054d4b9 (1 chunks, v1)

$ python -m doc_rag ask "How many days of sick leave do employees get?"
Q: How many days of sick leave do employees get?
A: Every employee gets **12 days of paid sick leave** per calendar year. [1]
model=mock-extractive mocked=True grounded=True latency_ms=... usage={'prompt_tokens': ..., 'completion_tokens': ..., 'total_tokens': ...}
Sources:
  [1] Leave Policy — Atlas Demo Corp (leave-policy.md, chunk 0, score 0.388114)

$ python -m doc_rag ask "What is the SLA for Model Gateway and who owns it?"
A: service: Model Gateway [1] owner: Platform Team [1]
```

## CLI commands

| Command | Kaam |
|---|---|
| `python -m doc_rag ingest <files/dirs...> [--tenant acme]` | Files/directories ingest karo |
| `python -m doc_rag ask "<question>" [--tenant acme] [--top-k 4]` | Answer + citations |
| `python -m doc_rag list [--tenant acme]` | Ingested documents |
| `python -m doc_rag delete <doc_id> [--tenant acme]` | Document + chunks delete |
| `python -m doc_rag stats` | Counts + active embedder/LLM |
| `python -m doc_rag serve [--port 8000]` | FastAPI server (uvicorn) |

## API examples (mock mode)

Server start karo: `uvicorn doc_rag.api:create_app --factory --port 8000`

=== "Windows PowerShell"

    ```powershell
    # Ingest text
    $body = @{ source = "hr.md"; title = "HR Policy"; text = "Employees get 12 days of sick leave and 24 days of annual leave." } | ConvertTo-Json
    Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/documents `
      -Headers @{ "X-Tenant-Id" = "acme" } -ContentType "application/json" -Body $body

    # Upload a file
    curl.exe -s -X POST http://127.0.0.1:8000/v1/documents/upload `
      -H "X-Tenant-Id: acme" -F "file=@sample_docs\leave-policy.md"

    # Ask
    $ask = @{ question = "How many days of sick leave do employees get?" } | ConvertTo-Json
    Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/ask `
      -Headers @{ "X-Tenant-Id" = "acme" } -ContentType "application/json" -Body $ask
    ```

=== "Linux / Bash"

    ```bash
    # Ingest text
    curl -s -X POST http://127.0.0.1:8000/v1/documents \
      -H "Content-Type: application/json" -H "X-Tenant-Id: acme" \
      -d '{"source":"hr.md","title":"HR Policy","text":"Employees get 12 days of sick leave and 24 days of annual leave."}'

    # Upload a file
    curl -s -X POST http://127.0.0.1:8000/v1/documents/upload \
      -H "X-Tenant-Id: acme" -F "file=@sample_docs/leave-policy.md"

    # Ask
    curl -s -X POST http://127.0.0.1:8000/v1/ask \
      -H "Content-Type: application/json" -H "X-Tenant-Id: acme" \
      -d '{"question":"How many days of sick leave do employees get?"}'
    ```

Endpoints:

| Method | Path | Notes |
|---|---|---|
| `GET` | `/healthz` | `{status, documents, chunks, embedder, llm}` |
| `POST` | `/v1/documents` | JSON `{source, text, title?, metadata?}` |
| `POST` | `/v1/documents/upload` | multipart `file` (+ optional `title`), max 5 MB |
| `GET` | `/v1/documents` | Tenant ke documents |
| `DELETE` | `/v1/documents/{doc_id}` | Tenant-scoped delete (204) |
| `POST` | `/v1/ask` | `{question, top_k?}` → answer + citations |

## Real mode (NVIDIA hosted models)

1. `.env.example` ko `.env` me copy karo (`.gitignore` me already ignored hai).
2. [build.nvidia.com](https://build.nvidia.com/) se `nvapi-...` API key lo, aur
   **current catalog se** ek chat model ID + ek embedding model ID verify karke
   `NVIDIA_MODEL` / `NVIDIA_EMBED_MODEL` me daalo (is repo me koi model ID hardcoded
   nahi hai — jaan-boojh kar, kyunki catalog badalta rehta hai).
3. `ATLAS_MOCK=0` set karke server/CLI chalao. Missing ya placeholder values par
   app fail-fast `ConfigError` deta hai (silent misconfiguration nahi).

| Variable | Default | Notes |
|---|---|---|
| `ATLAS_MOCK` | `1` | `1` = offline deterministic; `0` = real NVIDIA calls |
| `ATLAS_DB_PATH` | `atlas_rag.db` | SQLite file |
| `NVIDIA_API_KEY` | — | Real mode me required |
| `NVIDIA_BASE_URL` | `https://integrate.api.nvidia.com/v1` | OpenAI-compatible endpoint (verified 2026-12-18) |
| `NVIDIA_MODEL` | — | Chat completions model ID (catalog se verify karo) |
| `NVIDIA_EMBED_MODEL` | — | `/embeddings` support karne wala model ID |
| `ATLAS_CHUNK_SIZE` | `800` | characters |
| `ATLAS_CHUNK_OVERLAP` | `120` | characters, `< chunk_size` |
| `ATLAS_TOP_K` | `4` | retrieved chunks per question |

> **Kya verified hai vs nahi:** real-mode HTTP client ka request/response shape,
> batching, normalisation aur error mapping **mocked `httpx.MockTransport` tests se
> verified** hai (401→AuthError, 429→RateLimitError with Retry-After, 5xx→UpstreamError,
> timeout→ProviderTimeoutError). Ek **live NVIDIA API call nahi** chali kyunki is
> repo ke paas API key nahi hai. Key ke saath `ATLAS_MOCK=0` run karke pehli call
> khud verify karo.

## Tests (verified 2026-12-18)

```
$ pytest -o addopts="" -q
51 passed in 2.30s
```

| File | Kya cover hota hai |
|---|---|
| `tests/test_chunking.py` (7) | Empty/short/long text, exact char offsets, overlap carried, hard split, invalid args, token estimate |
| `tests/test_embeddings.py` (7) | Normalise/cosine properties, deterministic hashing embedder, related > unrelated, batching (2+1 calls), 401/429/503 mapping, wrong vector-count rejection |
| `tests/test_ingest.py` (9) | Text cleaning, stable namespaced `doc_id`, MD title, TXT/MD/CSV/JSON/HTML parsers, unsupported ext, invalid UTF-8, `parse_file` |
| `tests/test_store.py` (6) | float32 blob roundtrip, save/search/metadata filter, update bumps version & replaces chunks, delete cascade, edge cases, file persistence |
| `tests/test_llm.py` (7) | Prompt context numbering, extractive mock citations, no-overlap fallback, no-context refusal, NVIDIA chat parse, error mapping, timeout |
| `tests/test_pipeline.py` (8) | created/unchanged/updated, grounded answer + citation, refusal, **tenant isolation**, metadata filter, delete + stats, invalid input, file/dir ingest |
| `tests/test_api.py` (7) | `/healthz`, ingest→list→ask→delete flow, tenant header isolation, upload + title, unsupported/empty upload, tenant-scoped delete, 4xx validation |

## Project structure

```text
03-document-rag/
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
├── sample_docs/            # demo corpus: leave-policy.md, onboarding-faq.txt, services.csv
├── src/doc_rag/
│   ├── config.py           # env-driven Settings + real-mode validation
│   ├── errors.py           # AuthError, RateLimitError, UpstreamError, ProviderTimeoutError
│   ├── chunking.py         # recursive splitter + offsets + token estimate
│   ├── ingest.py           # txt/md/csv/json/html (+ lazy pypdf)
│   ├── embeddings.py       # HashingEmbedder + NvidiaEmbedder
│   ├── store.py            # SQLiteVectorStore (documents, chunks, float32 BLOBs)
│   ├── llm.py              # MockLLM (extractive) + NvidiaChatLLM
│   ├── pipeline.py         # RAGPipeline: ingest → retrieve → ask
│   ├── api.py              # FastAPI create_app()
│   └── cli.py              # python -m doc_rag
└── tests/
```

## Design decisions & honest limits

- **Why extractive mock LLM?** Real generation needs a key/network. The mock reads
  the same numbered context blocks, scores sentences by stemmed word overlap, and
  returns the best sentence **with its `[n]` citation** — isliye citations, grounding,
  tenant filtering aur refusals sab offline test ho jaate hain. Ye paraphrase ya
  reasoning nahi kar sakta.
- **Why hashing embeddings?** Vector math, storage, cosine search aur retrieval
  sab real hai; sirf *semantic model* offline deterministic hai. Limitation: synonyms
  bina shared tokens ke match nahi honge ("cardiac" vs "heart"). Real semantics ke
  liye `NvidiaEmbedder` (ya koi bhi embedding model) use karo — **dimension same
  rakho** jab tak store re-index na karo.
- **SQLite vector store** ek single-node, small-to-medium corpus (hazaaron chunks) ke
  liye hai; search Python me linear scan hai. Bade scale par pgvector / FAISS /
  dedicated vector DB par jao — `SQLiteVectorStore` ka interface wahi rehta hai.
- **Tenant header demo-grade isolation hai** — production me auth (JWT/session) se
  tenant derive karo aur DB-level row security lagao; client-supplied header par
  bharosa mat karo.
- **No streaming in this project** — `/v1/ask` synchronous JSON deta hai. Streaming
  ke liye Project 02 (SSE) aur book ka Part 09 dekho.
- **Same-named files in one tenant replace each other** (doc id sirf tenant + filename
  se banta hai). Different folders me same filename ho to `source` me relative path
  bhejo.
