---
title: Tools & Structured Output in LangChain 1.x
description: Defining @tool functions with Literal and Pydantic schemas, with_structured_output, and tool validation errors.
tags: [langchain, pydantic, agents]
status: evergreen
difficulty: intermediate
---

# 🛠️ LangChain Tools & Structured Output

## 1. Problem Pehle
Model tabhi sahi tool aur arguments pick karta hai jab tool schema aur docstring razor-sharp hon. Weak docstrings aur unvalidated `str` args hallucinations aur bad calls create karte hain.

## 2. Core Patterns (`langchain-core 1.9.5`)
- `@tool` decorator + `Literal[...]` + clear docstring + optional Pydantic `args_schema`.
- `llm.with_structured_output(PydanticModel)` — extraction/classification me reliable typed output.

```mermaid
flowchart LR
    Py["@tool + Type Hints + Docstring"] --> Schema["Auto JSON Schema"]
    Schema --> Model["ChatModel / create_agent"]
    Model --> Val["Pydantic Validates Args Before Execution"]
```

## 3. Hands-on Code (Verified in Project 05)

```python
from typing import Literal
from langchain_core.tools import tool
from pydantic import BaseModel, Field

class OrderQuery(BaseModel):
    order_id: str = Field(pattern=r"^ORD-\d+$", description="Order ID like ORD-101")
    detail: Literal["brief", "full"] = "brief"

@tool(args_schema=OrderQuery)
def lookup_order(order_id: str, detail: Literal["brief", "full"] = "brief") -> str:
    """Fetch verified shipping status for an order."""
    return f"{order_id} ({detail}): shipped"

print(lookup_order.args_schema.model_json_schema())
```

## 4. Interview Q&A

**Q1. `@tool` function me `Literal["brief", "full"]` use karne ka kya fayda hai?**
*Answer:* JSON schema me strict `enum` generate hota hai — model sirf allowed options dekhta hai aur galat strings execution se pehle Pydantic reject karta hai. Clear parameter descriptions aur bounded `Literal` / `Field(ge=..., le=...)` hints small open models me tool-argument hallucination error rate substantially drop karte hain.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LangChain Tools Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LangChain `@tool` me docstring kyun critical hoti hai?",
        "options": ["Wahi tool description ban kar LLM prompt ke tool schema me jaati hai", "Python runtime speed badhati hai", "Sirf Sphinx PDF ke liye hoti hai"],
        "answer": 0,
        "explain": "Model tool kab aur kaise call karna hai ye docstring aur parameter descriptions dekh kar hi decide karta hai."
      }
    ]
  }
  </script>
</div>

**Related:** [LangChain Core](core-concepts.md) · [Structured Outputs](../generative-ai/structured-outputs-and-function-calling.md) · [Project 05](../projects/05-langchain-app.md)
