---
title: Project 03 — Document RAG Assistant
tags: [projects, rag, fastapi]
status: evergreen
difficulty: intermediate
---

# 🛠️ Project 03 Walkthrough — Document RAG Assistant (+ HF Spaces Demo)

**Folder:** `projects/03-document-rag/` · **Tests:** `51 passed`

## Architecture & File Tour

```mermaid
flowchart LR
    Upload["Files (MD/TXT/CSV/JSON/PDF)"] --> Ingest["ingest.py + chunking.py"]
    Ingest --> Emb["embeddings.py (Hashing / NVIDIA)"]
    Emb --> Store[("store.py (SQLite + tenant filter)")]
    Q["Question + X-Tenant-Id"] --> Pipe["pipeline.py"] --> Ans["Answer + [1] Citations"]
```

- `src/doc_rag/store.py` — SQLite BLOB float32 vector store + `X-Tenant-Id` filtering + content-hash deduplication.
- `src/doc_rag/llm.py` — grounded citation prompting + extractive `MockLLM` fallback.

## Deploying Interactive UI on Hugging Face Spaces (Gradio Wrapper)
Portfolio me live clickable demo share karne ke liye project ke upar ek thin Gradio wrapper bana sakte ho:

```python
# space_app.py (for HF Spaces with Gradio SDK)
import gradio as gr
from doc_rag.config import Settings
from doc_rag.pipeline import build_pipeline

pipe = build_pipeline(Settings(mock=True, db_path=":memory:"))
pipe.ingest_directory("sample_docs")

def answer_q(q: str) -> str:
    res = pipe.ask(q)
    cites = "\n".join(f"[{c.index}] {c.source}" for c in res.citations)
    return f"{res.answer}\n\nSources:\n{cites}"

demo = gr.Interface(fn=answer_q, inputs="text", outputs="text", title="Atlas Document RAG Demo")
if __name__ == "__main__":
    demo.launch()
```

## Copyable Resume Bullet
- *Built a multi-tenant Document RAG service (`doc_rag`) with content-hash deduplication, overlapping chunking, SQLite float32 vector search, and grounded `[n]` citation enforcement, verified by 51 automated `pytest` tests.*

## Interview Q&A
**Q1. Document re-ingest karne par unchanged files dubara embed kyun nahi karte?**
*Answer:* SHA-256 content hash compare karke unchanged files skip kar dete hain, jisse embedding API cost aur latency zero lagti hai.

**Related:** [Projects Catalog](index.md) · [RAG Introduction](../rag/rag-introduction.md) · [Gradio & HF Spaces](../ai-frontends/gradio-streamlit-hf-spaces.md)
