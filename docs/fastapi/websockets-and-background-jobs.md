---
title: WebSockets & Background Jobs
description: Comparing SSE vs WebSockets for AI streaming, FastAPI BackgroundTasks vs durable job queues (Redis/ARQ/Celery).
tags: [fastapi, streaming, system-design]
status: evergreen
difficulty: intermediate
---

# 🔄 WebSockets & Background Jobs in FastAPI

## 1. Problem Pehle
1. User ne 50-page PDF upload kiya — agar HTTP handler synchronously chunk+embed karega to browser request `504 Gateway Timeout` degi!
2. Voice/agent sessions me server aur client dono side bidirectional messages chahiye — wahan plain SSE kaafi nahi hota.

## 2. Decision Matrix
- **SSE (`StreamingResponse`):** Server → client token streaming ke liye best (HTTP/2 friendly, auto-reconnect `Last-Event-ID`).
- **WebSockets (`@app.websocket`):** Bidirectional real-time voice/multi-turn live controls ke liye.
- **`BackgroundTasks`:** Tiny non-critical work (e.g. fire-and-forget audit log); **server crash par job lost!**
- **Durable Queue (Redis + ARQ/Celery/RQ):** Heavy PDF ingestion, re-indexing, batch evals — retries, backoff, DLQ ke saath!

```mermaid
flowchart LR
    Upload["POST /v1/documents"] -->|"202 Accepted (job_id)"| Queue["Redis Job Queue"]
    Queue --> Worker["Background Worker (parse, chunk, embed)"]
    Worker -->|"Update status"| DB[("Postgres")]
```

## 3. Hands-on Code (FastAPI Async Ingestion Job Pattern)

```python
import uuid
from fastapi import BackgroundTasks, FastAPI

app = FastAPI()
JOBS: dict[str, str] = {}

def process_doc(job_id: str, text: str) -> None:
    JOBS[job_id] = f"done:{len(text.split())}_words"

@app.post("/v1/ingest-async", status_code=202)
def enqueue(text: str, bg: BackgroundTasks):
    job_id = uuid.uuid4().hex[:8]
    JOBS[job_id] = "queued"
    bg.add_task(process_doc, job_id, text)
    return {"job_id": job_id, "status": "queued"}

@app.get("/v1/jobs/{job_id}")
def status(job_id: str):
    return {"job_id": job_id, "status": JOBS.get(job_id, "unknown")}
```

## 4. Interview Q&A

**Q1. Large PDF ingestion ke liye FastAPI `BackgroundTasks` kaafi kyun nahi hota?**
*Answer:* `BackgroundTasks` same API process ke andar RAM me chalta hai — worker pod restart/OOM par job gayab ho jaata hai aur API CPU starve hota hai. Heavy jobs ke liye external persistent queue (Redis/SQS) + separate worker process chahiye.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="WebSockets & Jobs Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "100-page PDF upload handle karte waqt recommended HTTP response pattern kya hai?",
        "options": ["202 Accepted with job_id + separate queue worker", "Block HTTP request for 5 minutes", "Client browser me embeddings compute karna"],
        "answer": 0,
        "explain": "Immediate 202 Accepted prevents HTTP timeouts and isolates heavy embedding work to workers."
      }
    ]
  }
  </script>
</div>

**Related:** [AI APIs with FastAPI](ai-apis-fastapi.md) · [NoSQL & Redis](../databases/nosql-and-caching.md) · [AI System Designs II](../system-design/ai-system-designs-2.md)
