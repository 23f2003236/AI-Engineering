---
title: Human-in-the-Loop (HITL) with interrupt()
description: Pausing LangGraph execution cleanly with interrupt() and resuming from checkpoints with Command(resume=...).
tags: [langgraph, agents, security]
status: evergreen
difficulty: intermediate
colab: notebooks/11_langgraph_state_hitl.ipynb
---

# 🙋 Human-in-the-Loop (HITL) — `interrupt()` & `Command(resume=...)`

## 1. Problem Pehle
Email send karna, database delete karna, ya production PR merge karna — aise high-risk actions ko bina insaan ki confirmation ke autonomous agent par chhodna dangerous hai. LangGraph `interrupt()` graph ko exact node par pause karke checkpoint save karta hai aur user approval ke baad `Command(resume=...)` se wahin se continue karta hai.

## 2. How `interrupt()` Works (`langgraph 1.3.4`)
1. Node ke andar `decision = interrupt({"draft": ...})` call hota hai.
2. Graph execution ruk jaata hai aur caller ko `"__interrupt__"` payload milta hai (compute zero waste during wait — user 2 ghante baad bhi approve kar sakta hai!).
3. Caller `graph.invoke(Command(resume={"approved": True}), config)` bhejta hai → node resume hokar `decision` receive karta hai!

```mermaid
sequenceDiagram
    Caller->>Graph: start_research(thread_id="t1")
    Graph->>Graph: draft -> human_approval -> interrupt()
    Graph-->>Caller: Paused (__interrupt__ draft payload)
    Note over Caller: User reviews draft (seconds or hours later)
    Caller->>Graph: Command(resume={"approved": True})
    Graph->>Graph: finalize -> END
    Graph-->>Caller: Final Approved Report
```

## 3. Hands-on Code (Verified in Project 06)

```python
from typing_extensions import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

class ReviewState(TypedDict):
    draft: str
    approved: bool

def gate(state: ReviewState):
    decision = interrupt({"review_draft": state["draft"]})
    return {"approved": bool(decision.get("approved", False))}

g = StateGraph(ReviewState)
g.add_node("gate", gate)
g.add_edge(START, "gate"); g.add_edge("gate", END)
app = g.compile(checkpointer=InMemorySaver())
cfg = {"configurable": {"thread_id": "hitl-1"}}
paused = app.invoke({"draft": "Deploy v2", "approved": False}, cfg)
print("Paused:", "__interrupt__" in paused)
done = app.invoke(Command(resume={"approved": True}), cfg)
print("Approved:", done["approved"])
```

## 4. Interview Q&A

**Q1. `interrupt()` vs purane `interrupt_before=[node]` me kya difference hai?**
*Answer:* `interrupt()` dynamic hai — node ke andar condition check karke sirf high-risk inputs par pause kar sakte ho aur `Command(resume=...)` se structured feedback wapas pass kar sakte ho.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LangGraph HITL Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Paused LangGraph `interrupt()` ko human decision ke saath resume karne ka current API kya hai?",
        "options": ["graph.invoke(Command(resume=decision), config)", "graph.restart()", "sys.exit(0)"],
        "answer": 0,
        "explain": "Command(resume=...) resumes execution from the saved checkpoint feeding decision into interrupt()."
      }
    ]
  }
  </script>
</div>

**Related:** [State & Persistence](state-and-persistence.md) · [AI Security](../production-ai/ai-security.md) · [Project 06](../projects/06-langgraph-agent.md)
