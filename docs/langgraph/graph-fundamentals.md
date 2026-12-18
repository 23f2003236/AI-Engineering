---
title: LangGraph Fundamentals
---

# LangGraph Fundamentals — State, Nodes, Edges, Checkpointing

## 1. Introduction

Workflow me jab "ek ke baad ek" kaafi nahi — **decision lo, loop chalao, retry karo, human
approval lo, state yaad rakho** — tab graph orchestration chahiye. LangGraph isi ke liye
hai: tum **state schema** define karte ho, **nodes** (functions) us state ko update karte
hain, aur **edges** (incl. conditional) flow decide karte hain. Yeh chapter core mechanics
+ production patterns (checkpointing, interrupts, error recovery) cover karta hai.

## 2. Why does this exist?

Agent loop ka nature: model → tools → model → ... — **cycles** chahiye. Chained LCEL me
cycles/branching/state awkward hote hain. LangGraph graph-first hai: cycle allowed,
state explicit, har step checkpointable — resume/replay/inspect possible. Isliye
`create_agent` bhi andar LangGraph hai ([Part 10](../langchain/core-concepts.md)).

## 3. Learning objectives

- StateGraph + state schema + reducers (add_messages jaisa append behavior)
- Nodes, edges, START/END, conditional edges
- Tool node integration
- Checkpointers (memory/Postgres) + thread IDs — durable execution
- Interrupts → human-in-the-loop
- Streaming modes, subgraphs, retry/error patterns, testing

## 4. Prerequisites

[LangChain Core](../langchain/core-concepts.md) + [Agent Fundamentals](../agentic-ai/agent-fundamentals.md)
(parallel padh sakte ho — patterns overlap hain).

## 5. Conceptual explanation

### State — the center of everything

State = typed dict/dataclass jo har node ke through flow karta hai. **Reducers** decide
karte hain updates kaise merge hote hain (replace ya append):

```python
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages

class State(TypedDict):
    messages: Annotated[list, add_messages]   # append+merge (id-based dedupe)
    research_topic: str                        # overwrite (last write wins)
    draft_report: str
    approval: bool
```

Reducer ka matlab: node `messages` return kare to **append** hota hai; `research_topic`
return kare to **replace**. Yeh explicit contract hai — "state kisne kaise badla" ka
answer graph definition me likha hota hai (debugging me gold).

### Nodes, edges, conditional edges

```python
from langgraph.graph import StateGraph, START, END

def plan(state: State) -> dict:
    return {"research_topic": state["messages"][-1].content}

def search(state: State) -> dict:
    return {"messages": [("assistant", f"[results for {state['research_topic']}]")]}

def needs_more(state: State) -> str:
    # routing logic — next node ka naam return karo
    return "search" if len(state["messages"]) < 3 else "write"

def write(state: State) -> dict:
    return {"draft_report": f"Report: {state['research_topic']} ..."}

builder = StateGraph(State)
builder.add_node("plan", plan)
builder.add_node("search", search)
builder.add_node("write", write)
builder.add_edge(START, "plan")
builder.add_edge("plan", "search")
builder.add_conditional_edges("search", needs_more, ["search", "write"])
builder.add_edge("write", END)
graph = builder.compile()
```

Flow: `START → plan → search → (loop if needed) → write → END`. Conditional edge
**routing function** se decide hota hai — branching/loops ka mechanism.

### Checkpointing — durable execution

Checkpointer har super-step ke baad state save karta hai. `thread_id` = conversation ka
key. Benefits: (1) long workflows resume (crash recovery); (2) time-travel debug
(purane step pe state inspect); (3) **interrupts** — workflow pause karke human input ka
wait, phir resume.

```python
from langgraph.checkpoint.memory import InMemorySaver     # memory; prod: Postgres/Redis savers

graph = builder.compile(checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "user-42-session-1"}}
graph.invoke({"messages": [...]}, config)                  # state persisted per thread
```

### Interrupts — human-in-the-loop

```python
graph = builder.compile(checkpointer=..., interrupt_before=["write"])
# invoke → "write" se pehle pause
# human review → approve/reject → graph.invoke(None, config) resume
```

Approval gates (email bhejne se pehle, DB write se pehle) — production agents ka
non-negotiable pattern hai jab actions destructive/expensive hain.

### Tool nodes + multi-agent

Tool calling loop ka graph form: model node → conditional (tool_calls?) → tool node →
model... `create_agent` ([Part 10](../langchain/core-concepts.md)) isi standard shape
generate karta hai. **Multi-agent:** har agent ek subgraph — supervisor node routing
decide karta hai, ya handoff pattern (ek agent doosre ko control de deta hai).

### Error recovery + testing

- **Retry policies:** nodes per retry config (transient errors pe).
- **Fallback edges:** node fail → fallback node (graceful degradation).
- **Testing:** graph ko deterministic nodes (mock LLM/tools) se test karo — state
  transitions assert karo; interrupt/resume flow bhi test.

## 6. Internal working

Super-step execution: active nodes parallel chalte hain, updates reducers se merge,
checkpoint save, next super-step. Channels = state fields ka runtime form. Interrupt =
graph state persisted + control wapas caller ko.

## 7. Visual explanation

```mermaid
flowchart TD
    START((START)) --> P["plan"]
    P --> S["search"]
    S --> C{"needs_more?"}
    C -->|"loop"| S
    C -->|"enough"| W["write"]
    W --> H{"interrupt_before=['write']<br/>human approval"}
    H -->|"approved"| E((END))
    H -->|"rejected"| S
```

**Diagram kya batata hai:** research-agent ka graph — loop (search retry/expansion),
approval gate, aur do exit paths. Yeh flowchart hi LangGraph code ka visual contract hai.

## 8. Code demonstration — runnable graph without API keys

```python
# langgraph_demo.py — pip install langgraph (memory checkpointer + interrupt)
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    messages: Annotated[list, add_messages]
    topic: str

def plan(state: State) -> dict:
    return {"topic": state["messages"][-1]["content"], "messages": [("assistant", "plan ready")]}

def search(state: State) -> dict:
    return {"messages": [("assistant", f"found: mock-results({state['topic']})")]}

def write(state: State) -> dict:
    return {"messages": [("assistant", f"report on {state['topic']}")]}

def route(state: State) -> str:
    # demo: ek search ke baad seedha write (loop ko chhota rakha)
    return "write"

b = StateGraph(State)
b.add_node("plan", plan); b.add_node("search", search); b.add_node("write", write)
b.add_edge(START, "plan"); b.add_edge("plan", "search")
b.add_conditional_edges("search", route, ["write"])
b.add_edge("write", END)

graph = b.compile(checkpointer=InMemorySaver(), interrupt_before=["write"])
cfg = {"configurable": {"thread_id": "t1"}}

state = graph.invoke({"messages": [("user", "Hinglish AI roadmap")]}, cfg)
print("paused before write? ->", "write" in graph.get_state(cfg).next)
state = graph.invoke(None, cfg)                # resume (approval mil gaya)
print("final:", state["messages"][-1]["content"])
```

## 9. Line-by-line explanation

- `add_messages` — messages reducer: append + id-dedupe (agent conversations ka standard).
- `interrupt_before=["write"]` — approval gate: write node ke **pehle** pause; state
  checkpoint me save.
- `graph.invoke(None, cfg)` — resume: same thread ka checkpoint se continue; `next`
  state se confirm hota hai.
- `route` returning node-name — conditional edges ka contract.

## 10. Execution aur 11. Expected output

```text
paused before write? -> True
final: report on Hinglish AI roadmap
```

Interrupt + resume ka poora lifecycle bina kisi LLM call ke — graph mechanics ka proof.

## 12. Practical application

- Project 06 (Research Agent): plan→search→write + approval + checkpoints.
- Capstone: document-processing workflow (ingest → validate → index → notify) with
  failure edges.
- Long-running jobs: durable execution + resume after deploy/restart.

## 13. Common mistakes

- **State schema loose rakhna** — TypedDict/Dataclass strict rakho; runtime surprises kam.
- **Reducer samajhna bhool jaana** — "mera update gayab kyun?" = overwrite vs append
  confusion.
- **Interrupts bina checkpointer** — pause/resume impossible; checkpointer required.
- **InMemorySaver production me** — restart par state lost; Postgres/Redis saver.
- **Conditional edge se invalid node name** — runtime error; compile-time verify with
  `["search", "write"]` list argument.

## 14. Performance aur security

- **Performance:** parallel nodes (fan-out) throughput; streaming modes (`values`/`updates`/
  `messages`) UI latency; checkpoint store latency (Postgres) tune.
- **Security:** tool nodes ko least-privilege; interrupt gates destructive actions par;
  thread_id access control (multi-tenant).
  ([security chapter](../production-ai/ai-security.md))

## 15. Exercises

1. Demo me loop add karo: `search` do baar (conditional edge counter se) — state me
   `iterations` field.
2. Rejection path: interrupt ke baad `rejected` flag → `search` wapas.
3. `updates` streaming mode se har node ka update print karo.
4. Deterministic test likho: mock nodes ke saath plan→search→write path assert.

**Answers:** 1 — reducer "overwrite" for counter field; conditional `route` reads it.
3 — `graph.stream(..., stream_mode="updates")` yields `{node: update}` dicts.

## 16. Interview Questions

**Q1. LangGraph kya solve karta hai jo simple chains nahi karti?**
*Answer:* Cycles, conditional branching, explicit shared state with reducers,
checkpointing/durable execution, human-in-the-loop interrupts, multi-agent orchestration
— complex stateful workflows. Linear DAG chains backward retries ya dynamic multi-step reflection handle nahi kar patin; LangGraph explicit state graph bana kar har transition testable banata hai.

**Q2. Reducer kya hai?**
*Answer:* Per-field merge function — node updates ko state me kaise apply hote hain
(append `add_messages` ya overwrite). Predictable concurrent-node update merging. Agar parallel fan-out branches same scalar field write karein bina reducer ke toh LangGraph conflict error raise karke silent race-condition data loss se bachata hai.

**Q3. Checkpointing + thread_id ka engineering value?**
*Answer:* Durable execution (crash resume), time-travel debugging, interrupt/resume
(HITL), per-conversation isolation. Thread id multi-tenant key bhi hai. Development me `InMemorySaver` fast tests deta hai, par multi-worker production restarts aur long HITL pauses ke liye Postgres/Redis checkpointer lagana chahiye.

**Q4. Agent vs deterministic workflow kab?**
*Answer:* Simple/known steps → deterministic graph (cheap, reliable). Open-ended tasks
needing model decisions → agent loop. Hybrid common: agent ke andar deterministic
subgraphs (extraction, formatting). Zyada predictable latency, kam cost, aur higher reliability hamesha deterministic graphs se aati hai; open loop autonomy sirf wahan lagao jahan dynamic planning essential ho.

## 17. Quick Revision

- State (TypedDict + reducers) → nodes → edges/conditional → compile → invoke/stream.
- Checkpointer + thread_id = durable, resumable, interruptable workflows.
- `interrupt_before` + `invoke(None, cfg)` = human-in-the-loop pattern.
- create_agent = LangGraph agent loop ka canned version.

## 18. Related Chapters & References

<div class="atlas-quiz" data-title="Quick Knowledge Check — LangGraph">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "LangGraph me Human-in-the-Loop pause/resume ke liye kya mandatory hai?",
        "options": ["Sirf print() statement", "Compiled graph me Checkpointer + thread_id", "Multiple GPUs"],
        "answer": 1,
        "explain": "Checkpointer super-step state ko persist karta hai taaki `interrupt()` par pause hokar `Command(resume=...)` se resume ho sake."
      },
      {
        "q": "State schema me `Annotated[list, add_messages]` reducer kya karta hai?",
        "options": ["Purane messages delete karta hai", "Naye messages ko existing list me append/merge karta hai", "Messages encrypt karta hai"],
        "answer": 1,
        "explain": "Reducers define karte hain ki node ka partial state return existing state ke saath overwrite hoga ya append."
      }
    ]
  }
  </script>
</div>

- [LangChain Core](../langchain/core-concepts.md) · [Agents](../agentic-ai/agent-fundamentals.md)
- Capstone workflow design: [Projects](../projects/index.md)

**References** (verified 2026-12-18):
- LangGraph docs — [docs.langchain.com/oss/python/langgraph](https://docs.langchain.com/oss/python/langgraph/)
- LangGraph repo — [github.com/langchain-ai/langgraph](https://github.com/langchain-ai/langgraph)
- Persistence concepts — LangGraph docs (checkpointers/interrupts guides)
