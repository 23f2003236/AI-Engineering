---
title: Pydantic v2 & Data Validation
description: Strict schemas, Field constraints, custom validators, model_validate_json, and LLM structured output contracts with Pydantic v2.
tags: [python, fastapi, genai]
status: evergreen
difficulty: beginner
---

# 🛡️ Pydantic v2 & Data Validation — APIs aur LLMs ka Safety Contract

## 1. Problem Pehle
AI apps me do untrusted data boundaries hoti hain: (1) user HTTP requests, aur (2) LLM JSON outputs. Python ke plain `dict` me runtime par `KeyError` ya wrong types silently ghus jaate hain. **Pydantic v2** Rust-powered (`pydantic-core`) validation deta hai jo fast bhi hai aur strict bhi.

## 2. Core Concepts & v1 → v2 Migration
- `BaseModel`, `Field(min_length=..., ge=..., le=...)`
- `@field_validator` & `@model_validator`
- **v2 API (current):** `.model_dump()`, `.model_dump_json()`, `Model.model_validate_json(raw)`, `model_config = ConfigDict(extra="forbid")`
- **Legacy v1 (avoid):** `.dict()`, `.json()`, `parse_raw()`, `class Config:`

```mermaid
flowchart LR
    Raw["Raw JSON (User / LLM)"] --> PV2["Pydantic v2 model_validate_json()"]
    PV2 -->|"valid"| Obj["Typed BaseModel Object"]
    PV2 -->|"invalid"| Err["ValidationError (422 / Retry Prompt)"]
```

## 3. Hands-on Code (Runnable)

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chunk_id: str = Field(min_length=1)
    score: float = Field(ge=0.0, le=1.0)

class RagDecision(BaseModel):
    action: Literal["answer", "refuse"]
    answer: str
    citations: list[Citation] = Field(default_factory=list)

    @field_validator("answer")
    @classmethod
    def clean_answer(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("answer cannot be blank")
        return v.strip()

if __name__ == "__main__":
    ok = RagDecision.model_validate_json('{"action":"answer","answer":"Leave is 12 days [1]","citations":[{"chunk_id":"d1:c0","score":0.91}]}')
    print(ok.model_dump())
    try:
        RagDecision.model_validate_json('{"action":"guess","answer":""}')
    except ValidationError as exc:
        print("Caught errors:", len(exc.errors()))
```

## 4. Production Notes & Common Mistakes
- **Pydantic Settings:** `pydantic-settings` se env vars parse karo taaki app startup par hi missing `NVIDIA_API_KEY` catch ho jaye (fail fast).
- **`extra="forbid"`:** LLM structured output me extra hallucinated JSON keys reject karne ke liye useful hai.

## 5. Interview Q&A

**Q1. Pydantic v2 v1 se itna fast kyun hai aur kaunse methods change hue?**
*Answer:* Core validation Rust (`pydantic-core`) me likha hai (5–50× faster). `.dict()` → `.model_dump()`, `.parse_raw()` → `.model_validate_json()`, `class Config` → `ConfigDict`. Extra fields silent ignore vs forbid (`extra='forbid'`) explicitly configure karna chahiye API boundaries aur LLM structured outputs ke hisaab se.

**Q2. FastAPI me Pydantic validation error ka HTTP status code kya hota hai?**
*Answer:* `422 Unprocessable Entity` (structured field-level error details ke saath). FastAPI field path (`loc`), error type, aur message JSON array return karta hai; custom exception handlers se sensitive raw input values redact kar sakte hain (`422 Unprocessable Content`).

## 6. Interactive Quiz

<div class="atlas-quiz" data-title="Pydantic v2 Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Raw JSON string ko direct Pydantic v2 model me parse karne ka current method kaunsa hai?",
        "options": ["Model.model_validate_json(raw)", "Model.parse_raw(raw)", "Model.from_dict(raw)"],
        "answer": 0,
        "explain": "Pydantic v2 me model_validate_json() parse_raw() ka current replacement hai."
      }
    ]
  }
  </script>
</div>

**Related:** [FastAPI Foundations](../fastapi/fastapi-foundations.md) · [Structured Outputs](../generative-ai/structured-outputs-and-function-calling.md) · [Python OOP](oop.md)
