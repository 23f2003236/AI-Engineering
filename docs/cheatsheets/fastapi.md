---
title: FastAPI & Pydantic v2 Cheatsheet
tags: [cheatsheet, fastapi]
---
# ⚡ FastAPI & Pydantic v2 Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

```python
from typing import Annotated
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

class ChatReq(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=20)

def get_tenant(x_api_key: str = Header(...)) -> str:
    if x_api_key != "secret":
        raise HTTPException(status_code=401, detail="Invalid key")
    return "tenant-a"

TenantDep = Annotated[str, Depends(get_tenant)]  # ALWAYS module-scope when using __future__ annotations!
app = FastAPI()

@app.post("/v1/chat")
async def chat(req: ChatReq, tenant: TenantDep):
    return {"tenant": tenant, "q": req.question}

@app.post("/v1/stream")
async def stream():
    async def gen():
        for tok in ["Hello ", "Atlas!"]:
            yield f"data: {tok}\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")
```

- **Sync vs Async:** `async def` ONLY with non-blocking async I/O (`httpx.AsyncClient`); blocking SDKs use plain `def` (runs in FastAPI threadpool).
- **Pydantic v2:** `model.model_dump()`, `Model.model_validate_json(raw)`, `ConfigDict`.
