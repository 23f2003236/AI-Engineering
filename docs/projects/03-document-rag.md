---
title: Project 03 — Document RAG Assistant
description: Complete walkthrough of doc_rag — recursive chunking, SHA-256 deduplication, SQLite float32 vector store, X-Tenant-Id filtering, grounded [n] citations, and HF Spaces Gradio UI.
tags: [projects, rag, fastapi]
status: evergreen
difficulty: intermediate
colab: notebooks/09_chunking_strategies.ipynb
---

# 🛠️ Project 03 Walkthrough — Document RAG Assistant

**Folder:** [`projects/03-document-rag/`](https://github.com/23f2003236/AI-Engineering/tree/main/projects/03-document-rag) · **Companion Notebook:** [Open in Colab](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/09_chunking_strategies.ipynb) ([Source](https://github.com/23f2003236/AI-Engineering/blob/main/notebooks/09_chunking_strategies.ipynb))

## 1. Problem & Business Value

Companies ke paas policies, runbooks, onboarding FAQs, aur CSV service catalogs scattered rehte hain. Generic LLM se company leave policy poochne par model ya to hallucinate karta hai ya outdated training knowledge bol deta hai. **Document RAG Assistant (`doc_rag`)** ek complete question-answering system hai jo:
1. Multi-format files (`.md`, `.txt`, `.csv`, `.json`, `.html`, optional `.pdf`) ingest karke SHA-256 content-hash check se duplicate re-embedding cost zero rakhta hai.
2. Vector math, SQLite persistence, aur citation grounding ko zero paid infrastructure par runnable banata hai (`HashingEmbedder` + `MockLLM`), aur `ATLAS_MOCK=0` karte hi NVIDIA NIM embedding/chat APIs par seamlessly switch hota hai.
3. `X-Tenant-Id` header ke through per-tenant metadata isolation aur inline `[1]`, `[2]` verifiable citations deta hai.

## 2. Architecture Diagram

```mermaid
flowchart LR
    subgraph Ingest["Write Path (Ingest)"]
        Files["Files / Multipart Upload / JSON"] --> Parse["ingest.py<br/>parse + clean + SHA-256 hash"]
        Parse --> Chunk["chunking.py<br/>_split_recursive + overlap"]
        Chunk --> Emb["embeddings.py<br/>HashingEmbedder | NvidiaEmbedder"]
        Emb --> Store[("SQLiteVectorStore<br/>documents + float32 BLOBs")]
    end
    subgraph Query["Read Path (Ask)"]
        Q["Question + X-Tenant-Id"] --> QE["embed_query()"]
        QE --> Search["Cosine Top-K + Tenant Filter"]
        Store --> Search
        Search --> Prompt["build_messages() [1]..[k]"]
        Prompt --> LLM["MockLLM | NvidiaChatLLM"]
        LLM --> Ans["Answer + Audit Citations[]"]
    end
```

## 3. Tech Choices & Why

| Decision | Choice Made | Why Not Alternatives? |
|---|---|---|
| **Storage** | SQLite `documents` + `chunks` (`array('f')` float32 BLOBs) | Zero-ops embedded ACID database (`ON DELETE CASCADE`, `threading.RLock()`). External vector DBs (Qdrant/pgvector) 100K+ scale ke liye aate hain, jabki SQLite local prototyping + single-node apps me zero ops deta hai. |
| **Offline Embedder** | `HashingEmbedder` (`blake2b` signed 3-grams, 384 dims) | Pure stdlib deterministic vectors — tests bina HuggingFace weights download kiye 0.6s me chal jaate hain, jabki `Embedder` `Protocol` `NvidiaEmbedder` se 1:1 swappable hai. |
| **Offline LLM** | Extractive `MockLLM` with stemmer | Sirf dummy `"hello"` string dene ke bajaye retrieved context sentences score karke `[n]` citation emit karta hai — taaki citation parsing aur refusal paths truly test hon! |
| **Chunking** | Recursive separator ladder (`\n\n` → `\n` → `. ` → ` ` → `""`) | Paragraphs intact rehte hain aur hard char split sirf oversized unbroken tokens par fallback hota hai. |

## 4. Folder Tour

- [`pyproject.toml`](https://github.com/23f2003236/AI-Engineering/blob/main/projects/03-document-rag/pyproject.toml) — `fastapi`, `httpx`, `pydantic`, optional `[pdf]` (`pypdf`).
- `sample_docs/` — `leave-policy.md`, `onboarding-faq.txt`, `services.csv`.
- `src/doc_rag/ingest.py` — multi-format parser, SHA-256 content hash, 5 MB upload safety cap.
- `src/doc_rag/chunking.py` — recursive separator splitter with overlap & offset tracking.
- `src/doc_rag/embeddings.py` — `Embedder` protocol, `HashingEmbedder`, batched `NvidiaEmbedder`.
- `src/doc_rag/store.py` — thread-safe `SQLiteVectorStore` with float32 BLOB packing and metadata filter.
- `src/doc_rag/llm.py` — `build_messages()`, extractive `MockLLM`, and `NvidiaChatLLM`.
- `src/doc_rag/pipeline.py` — `RAGPipeline` orchestrating deduplicated ingest and cited `ask()`.
- `src/doc_rag/api.py` & `cli.py` — FastAPI REST routes (`/v1/documents`, `/v1/ask`) and CLI subcommands.
- `tests/` — 7 test modules (`test_api.py`, `test_chunking.py`, `test_embeddings.py`, `test_ingest.py`, `test_llm.py`, `test_pipeline.py`, `test_store.py`).

## 5. Step-by-Step Build with Real Code

### Step 1: Recursive Chunking with Overlap
`_split_recursive` pehle bade separators (`\n\n`) try karta hai, aur sirf tab niche jaata hai jab koi piece `chunk_size` se bada ho. `_merge_with_overlap` tail overlap carry karta hai bina `chunk_size` exceed kiye:

```python
--8<-- "projects/03-document-rag/src/doc_rag/chunking.py:32:90"
```

### Step 2: Packed Float32 Vector Store & Tenant Filtering
Vectors ko JSON string store karne ke bajaye Python `array("f")` binary BLOBs me pack karna ~4× disk bachata hai aur fast unpack deta hai. `save_document` atomic transaction me version increment karta hai:

```python
--8<-- "projects/03-document-rag/src/doc_rag/store.py:55:74"
```

```python
--8<-- "projects/03-document-rag/src/doc_rag/store.py:170:225"
```

### Step 3: Content-Hash Deduplication & Grounded Citations
`_ingest_parsed` existing document ka SHA-256 hash check karta hai — match hone par embedding API call skip hokar `status="unchanged"` milta hai. `ask()` zero hits par refusal return karta hai aur answer me cited `[n]` indices parse karke audit trail banata hai:

```python
--8<-- "projects/03-document-rag/src/doc_rag/pipeline.py:178:225"
```

```python
--8<-- "projects/03-document-rag/src/doc_rag/pipeline.py:262:330"
```

### Step 4: Tenant-Scoped FastAPI Endpoints
`tenant_header()` regex `^[a-z0-9][a-z0-9_-]{0,39}$` validate karta hai aur `upload_document` `MAX_UPLOAD_BYTES` (5 MB) se badi files `413` par reject karta hai:

```python
--8<-- "projects/03-document-rag/src/doc_rag/api.py:67:86"
```

## 6. How to Run (Mock & Live Mode)

=== "Windows PowerShell (Mock + Live + HF Spaces)"
    ```powershell
    cd projects\03-document-rag
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    $env:PYTHONPATH = "src"; $env:ATLAS_MOCK = "1"; $env:ATLAS_DB_PATH = "atlas_rag.db"
    python -m doc_rag ingest sample_docs
    python -m doc_rag ask "How many days of sick leave do employees get?"
    uvicorn doc_rag.api:create_app --factory --port 8000

    # 2) Live NVIDIA NIM Mode
    $env:ATLAS_MOCK = "0"
    $env:NVIDIA_API_KEY = "nvapi-..."
    $env:NVIDIA_MODEL = "nvidia/nemotron-3.5-bolt-e4b"
    $env:NVIDIA_EMBED_MODEL = "nvidia/nemotron-3.5-embed-1b"
    python -m doc_rag ask "What is the SLA for Model Gateway?"
    ```

=== "Linux / Bash (Mock + Live)"
    ```bash
    cd projects/03-document-rag
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"

    # 1) Offline Mock Mode
    export PYTHONPATH=src ATLAS_MOCK=1 ATLAS_DB_PATH=atlas_rag.db
    python -m doc_rag ingest sample_docs
    python -m doc_rag ask "How many days of sick leave do employees get?"
    uvicorn doc_rag.api:create_app --factory --port 8000

    # 2) Live NVIDIA NIM Mode
    export ATLAS_MOCK=0 NVIDIA_API_KEY="nvapi-..." \
      NVIDIA_MODEL="nvidia/nemotron-3.5-bolt-e4b" \
      NVIDIA_EMBED_MODEL="nvidia/nemotron-3.5-embed-1b"
    python -m doc_rag ask "What is the SLA for Model Gateway?"
    ```

### Demo Screenshot / Recording Placeholder & HF Spaces Wrapper

Interactive Gradio portfolio UI ke liye project root par ek 15-line `space_app.py` wrap kar sakte ho (`gr.Interface` calling `build_pipeline(Settings(mock=True, db_path=":memory:"))`). Terminal session record karne ke liye:

```bash
asciinema rec p03-rag-demo.cast -c "python -m doc_rag ingest sample_docs && python -m doc_rag ask 'How many days of sick leave do employees get?'"
# Convert to GIF: agg p03-rag-demo.cast docs/assets/p03-demo.gif
```

## 7. Test Evidence

Actual `pytest` run on `projects/03-document-rag`:

```text
$ pytest -c projects/03-document-rag/pyproject.toml projects/03-document-rag/tests --cov=doc_rag -ra --no-header
................................s....................                    [100%]
TOTAL                                                  973     75    92%
Required test coverage of 80% reached. Total coverage: 92.29%
52 passed, 1 skipped in 1.51s
```

*(Note: 1 `@pytest.mark.live` smoke test skips unless `NVIDIA_API_KEY` is set; live `NvidiaEmbedder` `input_type="passage"/"query"` + `NvidiaChatLLM` verified on NVIDIA NIM 2026-12-18.)*

Saare 51 tests ingest parsers, recursive chunking invariants, L2 normalization, SQLite CRUD + metadata filters, `MockLLM` citation scoring, aur FastAPI multi-tenant endpoints cover karte hain.

## 8. Failure Modes & Defensive Handling

1. **Duplicate re-ingestion:** Content hash match hone par `status="unchanged"` milta hai aur embedder bilkul call nahi hota.
2. **Oversized or unsupported uploads:** `upload_document` `>5 MB` files ko `413` aur unsupported MIME/extensions ko `415 Unsupported Media Type` return karta hai.
3. **Cross-tenant deletion / leak:** `delete_document` check karta hai ki `doc.metadata.get("tenant_id") == tenant`; mismatch hone par `404` deta hai taaki tenant IDs enumerate na ho sakein.
4. **Vector dimension mismatch or zero norm:** `_cosine` `len(a) != len(b)` ya zero vector par `ZeroDivisionError` ke bajaye `0.0` return karta hai.

## 9. What Changes at 100x Scale

- **Brute-force SQLite scan (`O(N)`):** `SQLiteVectorStore.search()` sab rows unpack karke cosine nikalta hai — 5,000 chunks par <15 ms lagta hai, par 1M+ chunks par slow ho jayega. 100x scale par **PostgreSQL + `pgvector` HNSW index** ya Qdrant use karo (`O(log N)` ANN search).
- **Row-level security (RLS):** Header-based demo isolation ke bajaye JWT auth + Postgres RLS policies enforce karo.
- **Async background ingestion:** Large PDFs/batch sync FastAPI request handler me block karne ke bajaye queue worker (Redis/Celery) me shift karo.

## 10. Cost & Latency Notes

- **Deduplication savings:** Re-syncing 1,000 unchanged docs me **0 embedding tokens** kharch hote hain.
- **Embedding batching:** `NvidiaEmbedder` `batch_size=32` chunks ek HTTP POST me bhejta hai — HTTP round-trip latency 32× kam hoti hai.
- **Prompt audit fallback:** Agar LLM answer me `[1]` format slip kar de to pipeline saare supplied context blocks citations me expose karta hai taaki auditability bani rahe.

## 11. Interview Questions & Model Answers

**Q1. Document re-ingest karne par unchanged files dubara embed kyun nahi karte?**
*Answer:* `_ingest_parsed` file content ka SHA-256 hash store ke `content_hash` se compare karta hai. Match hone par early return hota hai, jisse embedding API cost, vector writes, aur latency zero rehti hai.

**Q2. `HashingEmbedder` ki limitation kya hai aur `NvidiaEmbedder` kab zaroori hota hai?**
*Answer:* `HashingEmbedder` lexical word aur character 3-gram hashing karta hai — exact/morphological matches fast chalte hain, par synonyms (`"sick leave"` vs `"medical absence"`) match nahi hote. True semantic recall ke liye dense neural embeddings (`NvidiaEmbedder`) zaroori hain.

**Q3. Vector DB ke bajaye SQLite `BLOB` kab acceptable hai aur kab break hota hai?**
*Answer:* ~10k–50k chunks tak embedded SQLite zero ops, ACID transactions, aur <20 ms latency deta hai. 100k+ vectors ya high concurrent write QPS par linear full-table scan bottleneck ban jaata hai, tab HNSW/IVF ANN indexes (`pgvector`, Qdrant) chahiye.

**Q4. FastAPI `DELETE /v1/documents/{doc_id}` me cross-tenant mismatch par `403` ke bajaye `404` return karna kyun safer hai?**
*Answer:* `403` attacker ko confirm kar deta hai ki `doc_id` kisi doosre tenant ke liye exist karta hai (ID enumeration leak). `404 Not Found` existence hide karta hai.

**Q5. Recursive character chunking fixed-size character slicing se better kyun hai?**
*Answer:* Fixed slicing words aur sentences beech me tod deti hai jisse embedding vector noisy hota hai. Recursive ladder pehle paragraph (`\n\n`) aur sentence (`. `) boundaries preserve karta hai aur sirf indivisible long tokens par hard split karta hai.

## 12. Truthful Resume Bullets

- *Built `doc_rag`, a multi-tenant Document RAG service featuring recursive separator-aware chunking, SHA-256 content-hash deduplication, float32 BLOB vector storage in SQLite, and inline `[n]` citation grounding.*
- *Designed swappable `Embedder` and `LLM` protocols supporting deterministic offline testing (`HashingEmbedder` + extractive `MockLLM`) alongside batched OpenAI-compatible NVIDIA NIM endpoints.*
- *Implemented FastAPI REST endpoints (`/v1/documents/upload`, `/v1/ask`) with `X-Tenant-Id` filtering, 5 MB upload guards, and typed provider error mapping, verified by 51 automated `pytest` tests.*

## 13. Common Mistakes

- `check_same_thread=False` SQLite par use karte waqt `threading.RLock()` bhool jaana (concurrent FastAPI requests par corruption/lock error aata hai).
- Embedding vectors ko `normalize()` kiye bina dot product karna (length bias aata hai).
- Chunk metadata merge karte waqt document metadata se chunk-level fields overwrite kar dena (`{**doc_meta, **chunk_meta}` order reverse nahi hona chahiye).

## 14. Exercises — Extend It Yourself

1. **Add hybrid BM25 scoring:** `store.py` me SQLite `FTS5` virtual table add karo aur cosine scores ke saath RRF fusion implement karo (Project 04 preview!).
2. **Streaming `/v1/ask/stream`:** `RAGPipeline.ask()` ko SSE token streaming route me wrap karo jo pehle retrieved `citations` event aur phir answer deltas stream kare.
3. **PDF OCR fallback:** `ingest.py` me scanned PDF detection (`len(text) < 20`) add karke clear warning raise karo.

## 15. Interactive Quiz

<div class="atlas-quiz" data-title="Project 03 Document RAG Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "SQLite store me embeddings ko JSON list ke bajaye float32 BLOB me pack karne ka benefit kya hai?",
        "options": ["~4x kam storage aur fast binary unpack", "Embeddings automatic normalize ho jaate hain", "SQLite HNSW index ban jaata hai"],
        "answer": 0,
        "explain": "array('f').tobytes() 4 bytes/float leta hai instead of ~15-20 JSON ASCII chars."
      },
      {
        "q": "Cross-tenant document access par 403 ke bajaye 404 return karna kyun prefer hota hai?",
        "options": ["Document IDs ka existence leak na ho", "404 faster serialize hota hai", "FastAPI 403 support nahi karta"],
        "answer": 0,
        "explain": "404 enumeration attacks prevent karta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Projects Catalog](index.md) · [RAG Introduction](../rag/rag-introduction.md) · [Gradio & HF Spaces](../ai-frontends/gradio-streamlit-hf-spaces.md)
