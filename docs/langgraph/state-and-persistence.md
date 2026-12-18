---
title: LangGraph State, Reducers & Persistence
description: Deep dive into TypedDict state schemas, Annotated reducers, InMemorySaver vs PostgresSaver, and checkpoint time-travel.
tags: [langgraph, agents, databases]
status: evergreen
difficulty: intermediate
---

# 💾 LangGraph State, Reducers & Durable Persistence

## 1. Problem Pehle
Multi-step agent runs minutes chal sakte hain ya beech me server restart ho sakta hai. Agar state sirf local variables me hai to crash par poora progress udd jaata hai aur debug karna mushkil hota hai.

## 2. Reducers & Checkpointers (`langgraph 1.3.4`)
- **Overwrite (default):** `topic: str` — node jo return kare wahi value set hoti hai.
- **Append Reducer (`Annotated[list[str], operator.add]`):** Har node naye items return karta hai jo existing list me merge hote hain!
- **`add_messages`:** Message IDs ke basis par smart append/update karta hai.
- **Checkpointer (`InMemorySaver` / `PostgresSaver`):** Har super-step par `thread_id` ke against checkpoint save hota hai — `graph.get_state(config)` aur `graph.get_state_history(config)` se time-travel inspect kar sakte ho!

```mermaid
flowchart LR
    S0["Checkpoint #0 (START)"] --> N1["Node: plan"]
    N1 --> S1["Checkpoint #1"]
    S1 --> N2["Node: research"]
    N2 --> S2["Checkpoint #2 (Resume / Time-Travel)"]
```

## 3. Hands-on Code (Verified `langgraph 1.3.4` Reducers + `get_state`)

```python
import operator
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

class S(TypedDict):
    logs: Annotated[list[str], operator.add]
    step: int

def a(state: S): return {"logs": ["step-a"], "step": 1}
def b(state: S): return {"logs": ["step-b"], "step": 2}

g = StateGraph(S)
g.add_node("a", a); g.add_node("b", b)
g.add_edge(START, "a"); g.add_edge("a", "b"); g.add_edge("b", END)
app = g.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "demo-1"}}
out = app.invoke({"logs": [], "step": 0}, cfg)
print(out, "| history snapshots:", len(list(app.get_state_history(cfg))))
```

## 4. Interview Q&A

**Q1. LangGraph me `operator.add` reducer kab bug create kar sakta hai?**
*Answer:* Agar tum retry loop me poori purani list dobara return kar do, to `operator.add` duplicate entries append kar dega — nodes ko sirf *new delta items* return karne chahiye.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LangGraph Persistence Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "`Annotated[list[str], operator.add]` wale state field me node `{'logs': ['new']}` return kare to kya hoga?",
        "options": ["'new' existing list ke end me append ho jayega", "Purani list overwrite ho jayegi", "TypeError aayega"],
        "answer": 0,
        "explain": "operator.add reducer merges newly returned list deltas onto the existing list."
      }
    ]
  }
  </script>
</div>

**Related:** [LangGraph Fundamentals](graph-fundamentals.md) · [Project 06 Research Agent](../projects/06-langgraph-agent.md)
