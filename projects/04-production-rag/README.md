# Project 04 — Production-Ready Hybrid RAG

Ek production-shaped **Hybrid RAG** system: Okapi BM25 (lexical) + Dense vectors (semantic) + **Reciprocal Rank Fusion (RRF)** + **Lexical Reranker** + **Maximal Marginal Relevance (MMR)** + **Thread-safe LRU/TTL Answer Cache** + **Incremental Sync** + **Offline Golden-Set Evaluation (`hit@k`, `MRR`, `nDCG`, `term_coverage`, `refusal_accuracy`)**.

Mock mode (`ATLAS_MOCK=1`) me zero external APIs ke saath run aur test hota hai; `ATLAS_MOCK=0` par NVIDIA API endpoints use karta hai.

## Architecture

```mermaid
flowchart LR
    Docs["sample_docs / API Upload / Sync"] --> Ingest["parse + clean + hash diff"]
    Ingest --> Store[("SQLiteStore\ndocs + chunks + vectors")]
    Ingest -->|"invalidate()"| Cache["AnswerCache\nLRU + TTL"]
    Q["User Query"] --> Cache
    Cache -->|"hit"| Resp["Grounded Answer + Citations"]
    Cache -->|"miss"| Hyb["HybridRetriever\nBM25 + Dense -> RRF"]
    Store --> Hyb
    Hyb --> Rerank["LexicalReranker + MMR"]
    Rerank -->|"score < min_relevance"| Refuse["Safe Refusal"]
    Rerank -->|"confident"| LLM["MockLLM / NvidiaChatLLM"]
    LLM --> Cache
    LLM --> Resp
    Golden["data/golden_set.json"] --> Eval["Offline Eval Harness"]
    Eval -->|"use_cache=False"| Resp
```

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects\04-production-rag
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest
    $env:PYTHONPATH = "src"
    $env:ATLAS_MOCK = "1"
    python -m prod_rag ingest sample_docs
    python -m prod_rag search "ingest-jobs queue" --mode hybrid --k 4
    python -m prod_rag ask "When does the gateway circuit breaker open?"
    python -m prod_rag eval
    uvicorn prod_rag.api:create_app --factory --port 8000
    ```

=== "Linux / Bash"

    ```bash
    cd projects/04-production-rag
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag ingest sample_docs
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag search "ingest-jobs queue" --mode hybrid --k 4
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag ask "When does the gateway circuit breaker open?"
    PYTHONPATH=src ATLAS_MOCK=1 python -m prod_rag eval
    PYTHONPATH=src ATLAS_MOCK=1 uvicorn prod_rag.api:create_app --factory --port 8000
    ```

## Sample input & expected output

```text
> python -m prod_rag eval
 #  hit     rr   ndcg    cov    ok  question
--------------------------------------------
 1    Y   1.00   1.00   1.00     -  Which queue do ingestion workers consume from?
...
hit@4=1.0  mrr=...  ndcg=...  term_coverage=...  refusal_accuracy=1.0
```

## Security & Troubleshooting

- **Secrets:** `.env` kabhi commit mat karo; `.env.example` copy karke `NVIDIA_API_KEY`, `NVIDIA_MODEL`, aur `NVIDIA_EMBED_MODEL` verify karke set karo.
- **Stale cache bug:** Har write (`ingest`, `sync`, `delete`) `cache.invalidate()` call karta hai taaki deleted docs cite na hon.
- **Real mode error:** Agar `ATLAS_MOCK=0` par `ConfigError` aaye, check karo ki teeno env vars (`NVIDIA_API_KEY`, `NVIDIA_MODEL`, `NVIDIA_EMBED_MODEL`) placeholder nahi hain.

## Possible improvements

- Replace `LexicalReranker` with a cross-encoder reranker endpoint (`NVIDIA` / local ONNX).
- Swap `SQLiteStore` + `AnswerCache` for PostgreSQL (`pgvector` + `tsvector`) and Redis for multi-worker scaling.
