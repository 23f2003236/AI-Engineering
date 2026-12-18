---
title: Memory, Callbacks & Tracing in LangChain 1.x
description: Replacing deprecated ConversationBufferMemory with message trimming and LangGraph checkpointers, plus BaseCallbackHandler telemetry.
tags: [langchain, observability]
status: evergreen
difficulty: intermediate
---

# 🧠 Memory & Callbacks in LangChain 1.x

## 1. Problem Pehle
Purane LangChain tutorials `ConversationBufferMemory` use karte the — jo deprecated ho chuka hai aur multi-user stateless APIs me break hota hai. Modern apps conversation history explicitly `messages` list + trimming/checkpointers se manage karti hain aur execution ko `BaseCallbackHandler` / LangSmith se trace karti hain.

## 2. Core Patterns
- **Memory:** Per-`thread_id` persisted state via LangGraph checkpointer (`InMemorySaver` → `PostgresSaver`) + message window trimmer (`trim_messages`) taaki context window overflow na ho.
- **Callbacks:** `BaseCallbackHandler` (`on_llm_start`, `on_llm_end`, `on_tool_start`, `on_tool_error`) token counts, step latencies, aur tool telemetry collect karta hai (jaise Project 05 `AtlasTraceCallback`).

```mermaid
flowchart LR
    Agent["create_agent"] -->|"hooks"| CB["AtlasTraceCallback"]
    CB --> Metrics["llm_calls, tool_calls, errors"]
    Agent -->|"thread_id"| Saver["Checkpointer / Message Window"]
```

## 3. Hands-on Code (Callback Telemetry Pattern)

```python
from langchain_core.callbacks import BaseCallbackHandler

class StepCounter(BaseCallbackHandler):
    def __init__(self):
        self.tools: list[str] = []
    def on_tool_start(self, serialized, input_str, **kwargs):
        self.tools.append((serialized or {}).get("name", "unknown"))

cb = StepCounter()
print("Callback ready:", cb.tools)
```

## 4. Interview Q&A

**Q1. `ConversationBufferMemory` kyun deprecate hua aur modern replacement kya hai?**
*Answer:* Global/in-memory object multi-user concurrency aur checkpointing me fit nahi tha; modern LangChain 1.x + LangGraph explicitly `messages` state + checkpointers (`thread_id`) + `trim_messages` use karta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Memory & Callbacks Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Stateless FastAPI server par multi-turn agent memory safely persist karne ka current pattern kya hai?",
        "options": ["LangGraph checkpointer (thread_id ke saath DB-backed)", "Global Python list variable", "Deprecated ConversationBufferMemory"],
        "answer": 0,
        "explain": "Thread-scoped DB checkpointers restarts aur horizontal scaling par bhi conversation state preserve karte hain."
      }
    ]
  }
  </script>
</div>

**Related:** [LangChain Core](core-concepts.md) · [LangGraph Persistence](../langgraph/state-and-persistence.md) · [Reliability & Observability](../production-ai/reliability-observability.md)
