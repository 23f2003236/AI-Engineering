---
title: LangChain & LangGraph Cheatsheet
tags: [cheatsheet, langchain, langgraph]
---
# 🕸️ LangChain 1.x & LangGraph 1.x Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

```python
# LangChain 1.x: current agent factory (replaces deprecated AgentExecutor/LLMChain)
from typing import Literal
from langchain.agents import create_agent
from langchain_core.tools import tool

@tool
def lookup_order(order_id: str, detail: Literal["brief", "full"] = "brief") -> str:
    """Look up order status."""
    return f"{order_id}: shipped ({detail})"

# LangGraph 1.x: StateGraph + Checkpointer + HITL interrupt()
from typing import Annotated
import operator
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

class State(TypedDict):
    notes: Annotated[list[str], operator.add]
    approved: bool

def gate(state: State):
    res = interrupt({"review": state["notes"]})
    return {"approved": bool(res["approved"])}

# Resume later: graph.invoke(Command(resume={"approved": True}), {"configurable": {"thread_id": "t1"}})
```

- **Workflow vs Agent:** Fixed steps → deterministic graph; dynamic multi-step tool choices → agent loop.
- **Persistence:** `InMemorySaver` (dev/tests) → `PostgresSaver` (production durability).
