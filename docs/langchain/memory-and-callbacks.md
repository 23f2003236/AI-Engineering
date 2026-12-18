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

## Flashcard Interview Q&As (Deep Review)

**Q2. LangChain `BaseCallbackHandler` aur `AsyncCallbackHandler` token streaming aur cost observability kaise trace karte hain?**
*Answer:* Callbacks har `on_llm_start`, `on_llm_new_token`, `on_tool_end`, aur `on_llm_error` hook par passively fire hote hain bina chain return types badle — TTFT, token count, aur errors clean Prometheus/OTel spans me emit hote hain. `[tags: langchain, observability]`

**Q3. Callback handler me exception raise hone par main chain execution par kya risk hota hai?**
*Answer:* Synchronous telemetry ya unguarded database write inside callback error raise kar de toh healthy LLM call fail ho sakti hai; observability callbacks ko fail-safe wrap aur async queue buffer karna chahiye. `[tags: langchain, reliability]`

**Q4. `RunnableConfig(callbacks=[...], tags=[...], metadata={...})` request-scoped tracing kyun safe banata hai?**
*Answer:* Global callback registration multi-user async requests me tenant IDs aur traces mix kar sakta hai, jabki call-time `RunnableConfig` har request ki isolated latency, user tier, aur correlation ID cleanly attach karta hai. `[tags: langchain, concurrency]`

**Q5. Conversation history summarization vs sliding-window trimming memory strategy me kya trade-off hai?**
*Answer:* Sliding window zero extra LLM cost aur zero latency deta hai par early constraints bhool jaata hai; background summarization facts preserve karta hai par extra LLM calls aur subtle summary drift laata hai. `[tags: langchain, memory]`

**Q6. Tool-calling history me `AIMessage(tool_calls)` ke bina sirf `ToolMessage` store karne se API error kyun aata hai?**
*Answer:* OpenAI/NIM/Anthropic APIs strictly expect karti hain ki har `tool` role message immediately apni matching `tool_call_id` wale assistant message ke baad aaye — history trimming ke dauran tool pairs ko atomically rakhna zaroori hai. `[tags: langchain, bugs]`

**Q7. LangChain `ConfigurableFields` / `.with_config()` A/B model switching me kaise use hota hai?**
*Answer:* Deployment redeploy ke bina runtime `configurable={'model': 'llama-3.1-8b', 'temperature': 0.1}` pass karke canary experiments aur tenant-tier model routing ek hi chain definition par run ho sakti hai. `[tags: langchain, deployment]`

**Q8. Retry policy `.with_retry(stop_after_attempt=3, wait_exponential_jitter=True)` kab galat mistakes ko aur kharab kar sakti hai?**
*Answer:* Agar validation `400` ya auth `401` exceptions ko filter na kiya jaaye toh blind retries non-recoverable errors par latency 7x badha kar upstream quota waste kar deti hain — sirf transient timeouts/429 retry karo. `[tags: langchain, resilience]`

**Q9. Streaming responses `.astream_events(version='v2')` SSE UI ko inner tool progress kaise dikhata hai?**
*Answer:* `astream_events` intermediate chain steps (`on_tool_start`, `on_chat_model_stream`) labeled JSON events me emit karta hai jisse frontend spinner ('Searching docs...') aur live token typing dono smoothly drive hote hain. `[tags: langchain, streaming]`

**Q10. Rate limiting client-side `InMemoryRateLimiter` multi-worker server par insufficient kyun hota hai?**
*Answer:* Four Uvicorn workers apni-apni separate memory spaces rakhte hain jisse effective rate 4x ho jaata hai; distributed production deployments me shared Redis token bucket mandatory hota hai. `[tags: langchain, scaling]`

**Q11. Custom callback ke through per-tenant token metering implement karte waqt `usage_metadata` miss ho toh fallback kya hai?**
*Answer:* Streaming mode me kuch providers final chunk (`stream_options={'include_usage': True}`) ke bina token counts omit karte hain — flag enable karo aur fallback tokenizer length estimate log karo. `[tags: langchain, cost]`
