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

## Flashcard Interview Q&As (Deep Review)

**Q2. LangGraph `TypedDict` state me mutable default `list` ke bajay `Annotated[list, operator.add]` kyun lagate hain?**
*Answer:* Parallel branches ya sequential steps jab partial state dict `{'logs': ['step1']}` return karti hain toh reducer overwrite ki jagah lists safely merge karta hai aur parallel `InvalidUpdateError` avoid karta hai. `[tags: langgraph, state]`

**Q3. `add_messages` reducer simple `operator.add` se messages state manage karne me kaise smarter hai?**
*Answer:* `add_messages` har message ID track karta hai — isliye same ID ke saath updated message upsert hota hai aur `RemoveMessage(id=...)` se stale tool outputs cleanly delete/compact kiye jaa sakte hain. `[tags: langgraph, state]`

**Q4. LangGraph `InMemorySaver` vs `PostgresSaver` production deployments me kab switch karna mandatory hai?**
*Answer:* `InMemorySaver` single-process dev aur unit tests ke liye great hai par pod restart ya horizontal scaling par saare HITL interrupts aur checkpoints gayab ho jaate hain; production me persistent DB saver mandatory hai. `[tags: langgraph, persistence]`

**Q5. `thread_id` aur `checkpoint_ns` multi-tenant isolation aur subgraphs me kya role play karte hain?**
*Answer:* `thread_id` checkpointer storage key define karta hai; server-side auth se `{tenant_id}:{conversation_id}` prefix enforce karne se ek tenant kisi doosre tenant ke paused workflow state ko replay nahi kar sakta. `[tags: langgraph, security]`

**Q6. LangGraph Time-Travel (`get_state_history` + `update_state`) production bug debugging kaise speed up karta hai?**
*Answer:* Har super-step ka serialized state snapshot store hone se developer exact failed checkpoint par inspect, state edit, aur fork karke bug reproduce aur test kar sakta hai bina poora chat replay kiye. `[tags: langgraph, debugging]`

**Q7. Graph state me Pydantic model vs `TypedDict` rakhne me validation vs performance trade-off kya hai?**
*Answer:* `TypedDict` zero runtime overhead deta hai jabki `BaseModel` root state har node transition par strict field types validate karta hai; internal graph speed ke liye `TypedDict` aur boundaries par Pydantic best balance deta hai. `[tags: langgraph, state]`

**Q8. Checkpointer payload bloat (`State` too large) kyun hota hai aur kaise avoid karte hain?**
*Answer:* Raw 10MB PDFs ya large NumPy arrays directly graph state me rakhne par har super-step snapshot serialize hokar Postgres/Redis choke karta hai — state me sirf artifact IDs/URIs store karo aur blobs object storage me rakho. `[tags: langgraph, performance]`

**Q9. `Store` (cross-thread Long-Term Memory) aur `Checkpointer` (thread-level persistence) me kya difference hai?**
*Answer:* Checkpointer sirf ek conversation `thread_id` ke steps yaad rakhta hai, jabki LangGraph `BaseStore` namespaces (`user_id`, `memories`) ke across user preferences aur learned facts persist karta hai. `[tags: langgraph, memory]`

**Q10. Node failure ke baad `graph.invoke(None, config)` resume karne par kahan se execution restart hoti hai?**
*Answer:* Last successful checkpoint ke **next** pending node se execution resume hoti hai, isliye completed retrieval nodes dubara LLM/API cost nahi kharch karte jab tak step khud side-effect boundary na tode. `[tags: langgraph, reliability]`
