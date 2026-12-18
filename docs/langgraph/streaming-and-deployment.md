---
title: LangGraph Streaming, Error Recovery & Deployment
description: Streaming modes (values, updates, messages), node retries, fallback routing, and Postgres deployment for LangGraph workflows.
tags: [langgraph, fastapi, production]
status: evergreen
difficulty: intermediate
---

# 🚀 LangGraph Streaming, Retries & Production Deployment

## 1. Problem Pehle
User 20-second research graph chalate waqt blank spinner nahi dekhna chahta, aur agar ek external search call timeout ho jaye to poora workflow crash nahi hona chahiye!

## 2. Streaming Modes + Retry Recovery
- `stream_mode="updates"`: Har node complete hone par sirf uska state delta emit karta hai (progress UI ke liye best: *"Searching docs..." → "Drafting report..."*).
- `stream_mode="messages"`: LLM tokens real-time stream karta hai!
- `stream_mode="values"`: Har super-step par poori state snapshot.
- **Error Recovery (Project 06 pattern):** Node transient failure catch karke `attempts` increment karta hai → conditional edge `attempts <= max_retries` par retry ya `fallback_draft` node par degrade karta hai!

```mermaid
flowchart LR
    Node["Search Node"] -->|"TransientError"| Route{"attempts <= max?"}
    Route -->|"Yes"| Node
    Route -->|"No"| FB["fallback_draft (Graceful Degradation)"]
```

## 3. Hands-on Code (`updates` Streaming Demo)

```python
from typing_extensions import TypedDict
from langgraph.graph import END, START, StateGraph

class S(TypedDict):
    msg: str

g = StateGraph(S)
g.add_node("step1", lambda s: {"msg": s["msg"] + " -> fetched"})
g.add_node("step2", lambda s: {"msg": s["msg"] + " -> drafted"})
g.add_edge(START, "step1"); g.add_edge("step1", "step2"); g.add_edge("step2", END)
app = g.compile()

for chunk in app.stream({"msg": "start"}, stream_mode="updates"):
    print("Update:", chunk)
```

## 4. Interview Q&A

**Q1. LangGraph me `stream_mode="updates"` vs `"messages"` UI me kaise use hote hain?**
*Answer:* `"updates"` node-level progress badges (`Planning -> Retrieving`) dikhata hai; `"messages"` chat bubble me token-by-token typing effect deta hai. Dual mode `stream_mode=["updates", "messages"]` combine karke ek hi SSE connection par status spinners aur smooth token streaming dono drive kar sakte hain.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LangGraph Streaming Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Har node finish hone par sirf us node ke state changes UI ko bhejne ke liye kaunsa stream_mode best hai?",
        "options": ["updates", "debug_only", "blocking"],
        "answer": 0,
        "explain": "stream_mode='updates' emits `{node_name: delta}` after each node finishes."
      }
    ]
  }
  </script>
</div>

**Related:** [Graph Fundamentals](graph-fundamentals.md) · [Project 06 Walkthrough](../projects/06-langgraph-agent.md) · [Project 08 Capstone](../projects/08-ai-capstone.md)
