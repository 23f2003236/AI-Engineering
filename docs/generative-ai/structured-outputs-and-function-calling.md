---
title: Structured Outputs & Function Calling
description: Enforcing strict JSON schemas, Pydantic validation retry loops, tool schemas, and safe tool dispatch in GenAI apps.
tags: [genai, python, pydantic]
status: evergreen
difficulty: intermediate
colab: notebooks/06_prompting_structured_output.ipynb
---

# 📐 Structured Outputs & Function Calling

## 1. Problem Pehle
Free-form text strings downstream software (`SQL`, `API calls`, `UI cards`) ke liye fragile hote hain. Agar model `"Sure! Here is JSON: ..."` bol de to `json.loads()` crash hota hai. **Structured Outputs** aur **Function Calling** LLM ko typed API contracts me bandhte hain.

## 2. Internal Mechanics
- **Tool Calling Protocol:** Request me `tools: [{"type": "function", "function": {"name": ..., "parameters": JSON_SCHEMA}}]` jaata hai. Model `finish_reason="tool_calls"` ke saath structured `arguments` emit karta hai — app khud function run karke `role="tool"` message wapas bhejti hai!
- **Schema Validation Loop:** Model JSON output → Pydantic `model_validate_json()` → error aane par validation traceback ke saath 1 bounded self-correction retry!

```mermaid
sequenceDiagram
    App->>LLM: User prompt + Tool JSON Schemas
    LLM-->>App: tool_call(name="get_sla", args={"tier":"P1"})
    App->>App: Validate args via Pydantic + Execute
    App->>LLM: role="tool", content="SLA = 4h"
    LLM-->>App: Grounded Final Answer
```

## 3. Hands-on Code (Runnable Schema Retry Wrapper)

```python
from pydantic import BaseModel, Field, ValidationError

class ExtractedTicket(BaseModel):
    category: str
    severity: int = Field(ge=1, le=5)

def parse_with_repair(raw_outputs: list[str]) -> ExtractedTicket:
    last_err = None
    for raw in raw_outputs:
        try:
            return ExtractedTicket.model_validate_json(raw)
        except ValidationError as exc:
            last_err = exc
    raise ValueError(f"Failed after retries: {last_err}")

if __name__ == "__main__":
    # Simulates model fixing invalid severity=99 on retry
    print(parse_with_repair(['{"category":"rag","severity":99}', '{"category":"rag","severity":2}']))
```

## 4. Interview Q&A

**Q1. Structured output mode (`response_format` / constrained decoding) vs plain JSON prompting me kya difference hai?**
*Answer:* Prompting sirf request karta hai (syntax errors possible); constrained decoding/strict schema logit masking se invalid JSON tokens ko sampling level par hi block karta hai. Trade-off yeh hai ki overly rigid JSON grammar kabhi reasoning steps skip kara deti hai — short optional `reasoning` field schema ke start me rakhne se quality recover hoti hai.

**Q2. Tool arguments execute karne se pehle server-side validation kyun zaroori hai?**
*Answer:* Prompt injection ya hallucination se model galat paths (`../../etc/passwd`) ya out-of-range numbers bhej sakta hai — hamesha Pydantic + allowlist validate karo. Schema validation ke alawa path containment (`Path.relative_to`), read-only DB connections, aur tenant scope checks enforce karne chahiye kyunki LLM outputs untrusted inputs hain.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Structured Outputs Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Function calling me actual Python function kaun execute karta hai?",
        "options": ["Tumhara application server (model sirf tool name + JSON args return karta hai)", "LLM weight matrix ke andar", "Browser CSS"],
        "answer": 0,
        "explain": "Model tool invocation propose karta hai; tumhara app validate aur execute karke result wapas bhejta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Prompt Engineering](prompt-engineering.md) · [Pydantic v2](../python/pydantic-and-data-validation.md) · [NVIDIA Chat & Tools](../nvidia-nim/nvidia-chat-streaming-tools.md)
