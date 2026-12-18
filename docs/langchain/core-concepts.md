---
title: LangChain Core Concepts
---

# LangChain Core Concepts — Current Architecture (LangChain 1.x)

## 1. Introduction

LangChain ke naam se confusion common hai: `langchain`, `langchain-core`, `langgraph`,
partner packages (`langchain-openai`, `langchain-nvidia-ai-endpoints` type) — ecosystem me
saat packages. Yeh chapter map deta hai, core primitives sikhata hai, aur ek working agent
banata hai — **current APIs** ke saath, deprecated patterns ko naam kar ke.

## 2. Why does this exist?

Framework ka value: standard abstractions (chat models, tools, retrievers) jisse provider
swapping trivial hai, ecosystem integrations (vector stores, loaders), tracing/eval
tooling (LangSmith), aur orchestration (LangGraph). Tumhe framework **use** karna aana
chahiye — aur framework **ke bina bhi** yeh patterns likh sakte hon (jo is book ke baaki
chapters me tumne already kiya hai — yeh awareness hi senior-engineer signal hai).

## 3. Learning objectives

- Package map: core vs orchestration vs integrations
- Messages (System/Human/AI/Tool), chat models, init patterns
- Tools: `@tool` decorator, schemas, tool calling loop
- Structured output + streaming
- Runnables (LCEL) ki concept — composition ab LangGraph me kahan shift hui
- LangSmith tracing + production patterns (error handling, caching, testing)

## 4. Prerequisites

[Prompt Engineering](../generative-ai/prompt-engineering.md) + [NVIDIA Chat & Tools](../nvidia-nim/nvidia-chat-streaming-tools.md).

## 5. Conceptual explanation

### Package map (2026 snapshot — verify at install time)

| Package | Role |
|---|---|
| `langchain-core` | Base abstractions: messages, Runnables, tool schema |
| `langchain` | Agent factory (`create_agent`), high-level pieces |
| `langgraph` | Graph orchestration, checkpointing ([Part 11](../langgraph/index.md)) |
| `langchain-openai` / provider pkgs | ChatModel integrations (OpenAI-compatible base class se NVIDIA bhi) |
| `langchain-community` | Loaders, vector stores, legacy integrations |

### Messages aur chat models

```python
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

messages = [
    SystemMessage(content="Tum ek precise assistant ho."),
    HumanMessage(content="RAG do lines me samjhao"),
]
```

Chat model abstraction provider-agnostic hai — NVIDIA ke liye OpenAI-compatible
`ChatOpenAI` subclass with custom `base_url` common pattern hai (provider package ya
`langchain-nvidia-ai-endpoints` — install-time availability verify karo):

```python
import os
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model=os.environ["NVIDIA_MODEL"],                    # catalog-verified ID
    base_url=os.environ["NVIDIA_BASE_URL"],              # https://integrate.api.nvidia.com/v1
    api_key=os.environ["NVIDIA_API_KEY"],
    temperature=0.2,
)
print(llm.invoke(messages).content)
```

### Tools — `@tool` decorator

```python
from langchain_core.tools import tool

@tool
def get_order_status(order_id: str) -> str:
    """Fetch current status for an order ID (e.g., 'ORD-123')."""
    # real implementation: DB/API lookup
    return f"Order {order_id}: shipped, ETA 2 days"

print(get_order_status.name, "|", get_order_status.description)
```

Docstring = model ke liye tool description — quality critical
([prompt engineering](../generative-ai/prompt-engineering.md) me dekha). Type hints se
JSON schema auto-generate hota hai.

### `create_agent` — the current agent factory

Purane tutorials ka `initialize_agent` / `AgentExecutor` **deprecated** hai — migration
guide [docs.langchain.com](https://docs.langchain.com/) par hai. Current pattern:

```python
from langchain.agents import create_agent

agent = create_agent(
    model=llm,
    tools=[get_order_status],
    system_prompt="Order-tracking assistant. Tools use karke precise answers do.",
)
result = agent.invoke({"messages": [HumanMessage(content="ORD-123 ka status?")]})
print(result["messages"][-1].content)
```

Andar LangGraph chal raha hai (agent = graph) — [next part](../langgraph/graph-fundamentals.md)
me wo mental model deep karenge. Loop: model → tool_calls → execute → model → final.

### Structured output

```python
from pydantic import BaseModel

class Ticket(BaseModel):
    category: str
    urgency: int

structured_llm = llm.with_structured_output(Ticket)
ticket = structured_llm.invoke("refund nahi mila 3 din se, urgent!")   # Ticket object
```

(Structured output support per model verify karo — catalog page.)

### Runnables — concept

LCEL (LangChain Expression Language) pipelines (`prompt | llm | parser`) abhi bhi core
primitive hain — sab kuch ek Runnable hai jo `invoke/stream/batch` support karta hai.
Complex workflows ab **LangGraph** me banate hain (branching, loops, state) — LCEL simple
linear chains ke liye.

### LangSmith tracing

`LANGSMITH_TRACING=true` + keys env me → har run trace (inputs, outputs, token usage,
latency, tool calls) LangSmith UI me — debugging + eval ka standard tool. Offline/privacy
option: self-hosted ya tracing off + structured logs
([observability](../production-ai/reliability-observability.md)).

## 6. Internal working

`create_agent` internally ek LangGraph graph banata hai: model node + tool node +
conditional edges (finish_reason check). Tool schemas OpenAI-compatible `tools` param me
serialize hote hain ([tool calling](../generative-ai/prompt-engineering.md) ka protocol).

## 7. Visual explanation

```mermaid
flowchart LR
    M["HumanMessage"] --> AG["LangGraph agent loop<br/>(model node ↔ tool node)"]
    AG -->|"tool_calls"| T["Tools<br/>@tool functions"]
    T --> AG
    AG -->|"final"| OUT["AIMessage / structured output"]
    AG -.-> TS["LangSmith traces"]
```

## 8. Code demonstration — mini agent with mock model

```python
# langchain_demo.py — tool registration + schema introspection (no API call needed)
from langchain_core.tools import tool

@tool
def lookup_doc(doc_id: str, section: str | None = None) -> str:
    """Retrieve document content by ID, optionally a specific section."""
    return f"[mock] content of {doc_id}/{section or 'all'}"

@tool
def escalate_to_human(reason: str) -> str:
    """Escalate conversation to a human agent when confident answer is not possible."""
    return f"[mock] escalated: {reason}"

if __name__ == "__main__":
    for t in (lookup_doc, escalate_to_human):
        schema = t.args
        print(f"{t.name}: {schema}  → {t.description[:50]}...")
```

Expected output:

```text
lookup_doc: {'doc_id': {'title': 'DocId', 'type': 'string'}, 'section': ...}  → Retrieve document content by ID, optionally a spec...
escalate_to_human: {'reason': {'title': 'Reason', 'type': 'string'}}  → Escalate conversation to a human agent when co...
```

Type hints → JSON schema auto-generated — yeh output schema introspection hai jo tools
ke "model contract" ko test karne ka fast tarika hai.

## 9. Common mistakes

- **Purane tutorials copy** — `LLMChain`, `AgentExecutor`, `initialize_agent` deprecated;
  migration guide use karo.
- **Docstrings weak** — model ka tool selection galat; description = prompt engineering.
- **Provider package versions mismatch** — core/integration versions align rakho
  (requirements pin).
- **Tracing on with secrets** — LangSmith me env vars/PII redact rules set karo.

## 10. Practical application, exercises, interview questions (condensed)

**Practical:** support assistants (tools + escalation), internal knowledge agents,
eval/tracing pipelines.

**Exercises:**
1. `langchain_demo.py` chalao — schemas introspect karo.
2. `create_agent` se real NVIDIA agent banao (2 tools) — env verify karke.
3. `with_structured_output` se JSON extraction — Pydantic validate.
4. LangSmith trace dekho — ek run ka tool loop samjho.

**Interview Q: LangChain ab kya deta hai jo tum khud likh sakte the?**
*Answer:* Standardised abstractions (provider-swap), ecosystem integrations, tracing/eval
tooling, battle-tested agent loops. Tradeoff: abstraction layer + version churn. Senior
answer: "kab kya use karna hai" = complexity vs leverage decision.

**Interview Q: Deprecated API kaise handle karte ho codebase me?**
*Answer:* Docs migration guides, pinned versions, deprecation warnings CI me visible,
gradual refactor with tests.

## 11. Quick Revision

- Packages: core (abstractions), langchain (agents), langgraph (orchestration), provider
  integrations.
- Messages/ChatModel/tools = primitives; `create_agent` = current factory.
- Structured output via `.with_structured_output`; tracing via LangSmith.
- Deprecated APIs: migrate — docs jeetega.

## 12. Related Chapters & References

<div class="atlas-quiz" data-title="Quick Knowledge Check — LangChain 1.x">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LangChain 1.x me tool-calling agent banane ka current API kaunsa hai?",
        "options": ["initialize_agent / AgentExecutor", "langchain.agents.create_agent", "LLMChain"],
        "answer": 1,
        "explain": "Purane LLMChain aur AgentExecutor deprecated hain; current API `create_agent` hai jo internally LangGraph par chalta hai."
      },
      {
        "q": "@tool function me docstring aur type hints kyun critical hain?",
        "options": ["Unse auto-generated JSON Schema aur model ke liye tool instructions banti hain", "Sirf Sphinx docs ke liye", "Python interpreter ko fast karne ke liye"],
        "answer": 0,
        "explain": "Model tool selection aur argument values docstring + JSON schema dekh kar hi decide karta hai."
      }
    ]
  }
  </script>
</div>

- [LangGraph](../langgraph/graph-fundamentals.md) — orchestration deep dive
- [Agentic AI](../agentic-ai/agent-fundamentals.md) — patterns beyond frameworks

**References** (verified 2026-12-18):
- LangChain docs — [docs.langchain.com](https://docs.langchain.com/)
- langchain-core — [python.langchain.com](https://python.langchain.com/api_reference/core/index.html)
- LangSmith — [docs.smith.langchain.com](https://docs.smith.langchain.com/)

## Flashcard Interview Q&As (Deep Review)

**Q1. LangChain `1.x` me `create_agent` aur custom `ChatNVIDIA` / `ChatOpenAI` binding kis pattern par kaam karte hain?**
*Answer:* Modern `langchain` `create_agent` tool-calling agent graph wrap karta hai jahan `@tool` functions aur structured Pydantic response schemas bind hote hain, jabki deterministic linear pipes `ChatPromptTemplate | model | parser` LCEL par chalte hain. `[tags: langchain, agents]`

**Q2. LangChain `RunnableWithFallbacks` vs manual try-except wrapper production pipelines me kaise help karta hai?**
*Answer:* `with_fallbacks([backup_chain])` `.invoke()`, `.astream()`, aur `.batch()` sabhi LCEL interfaces preserve karte hue primary model 429/timeout par backup runnable seamlessly chalata hai bina downstream pipe code badle. `[tags: langchain, reliability]`

**Q3. `RunnableParallel` independent retrieval branches par latency kaise kam karta hai?**
*Answer:* Agar RAG prompt me BM25 search, Dense search, aur metadata lookup ek saath chalane hon toh `RunnableParallel` unhe ThreadPool ya `asyncio` tasks me concurrently execute karke total wait ko `max(latencies)` tak laata hai. `[tags: langchain, concurrency]`

**Q4. LangChain `with_structured_output(Schema)` internally native tool calling vs JSON schema kab pick karta hai?**
*Answer:* Model provider native constrained decoding support kare toh `json_schema` mode strict grammar enforce karta hai, warna tool-calling function schema ya prompt+Pydantic parser bind karta hai — verify karo ki chosen mode validation errors properly raise kare. `[tags: langchain, structured-output]`

**Q5. `RunnablePassthrough.assign()` RAG LCEL pipes me original keys preserve karke naye fields kaise add karta hai?**
*Answer:* Dict inputs par `.assign(context=retriever | format_docs)` original `question` aur metadata preserve karte hue sirf `context` key compute aur merge karta hai, jisse awkward lambda plumbing kam hoti hai. `[tags: langchain, lcel]`

**Q6. LangChain dependency bloat aur abstraction leaks se bachne ke liye boundaries kahan draw karte hain?**
*Answer:* Core business domain logic, SQL repositories, aur security checks plain Python modules me rakho aur LangChain ko sirf adapter/orchestration layer par rakhne se SDK upgrades painless aur code debuggable rehta hai. `[tags: langchain, architecture]`

**Q7. `RunnableLambda` me sync function pass karne par async `.ainvoke()` kaise chalta hai?**
*Answer:* LCEL sync callables ko threadpool (`run_in_executor`) par wrap karke async compatibility deta hai, par high-QPS I/O endpoints ke liye native `async def` coroutine (`RunnableLambda(afunc=...)`) wrap karna thread starvation bachata hai. `[tags: langchain, asyncio]`

**Q8. Document splitters me `RecursiveCharacterTextSplitter` separators order `['\n\n', '\n', ' ', '']` kyun matter karta hai?**
*Answer:* Pehle paragraph boundaries try hone se semantic coherence preserve hoti hai; sirf jab ek paragraph `chunk_size` cross kare tab line ya space split lagta hai — naive fixed slices mid-word tod deti hain. `[tags: langchain, chunking]`

**Q9. `InMemoryChatMessageHistory` ya `trim_messages` long multi-turn chats me context overflow kaise rokte hain?**
*Answer:* `trim_messages` token counter ke saath system prompt preserve karte hue purane user/assistant turns FIFO drop karta hai taaki context budget overflow aur sudden `400 context_length_exceeded` errors na aayein. `[tags: langchain, memory]`

**Q10. LangChain fake/mock testing ke liye `FakeListChatModel` ya custom `RunnableLambda` kyun useful hain?**
*Answer:* CI me zero API billing ke saath chain routing, tool-call parsing, aur fallback recovery deterministically test ho jaate hain, jabki live NIM integration ke liye optional `@pytest.mark.live` parity rakhi jaati hai. `[tags: langchain, testing]`

**Q11. Tool error handling me `handle_tool_error=True` return karne ka UX aur reliability effect kya hai?**
*Answer:* Tool validation failure par process crash hone ke bajay informative error string LLM ko wapas tool message me jaati hai jisse model khud arguments repair karke second attempt me succeed ho sakta hai. `[tags: langchain, tools]`
