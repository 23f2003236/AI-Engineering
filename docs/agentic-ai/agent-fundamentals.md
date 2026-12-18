---
title: Agent Fundamentals
---

# Agent Fundamentals — Loops, Memory, Guardrails aur Jab Agent NAHI Banana

## 1. Introduction

Sabse pehle ek uncomfortable truth: **agent har problem ka solution nahi hai.** Deterministic
workflow predictable, sasta, debuggable hai. Agent tabhi justified hai jab task genuinely
open-ended ho — steps pehle se known nahi, model ke decisions se path decide hota hai.
Yeh chapter dono sides cover karta hai: kab agent banana aur (jab banana hai) to
production-grade kaise banana.

## 2. Why does this exist?

Ek LLM call ek "single response" hai. Kaafi real tasks me steps depend karte hain pichle
result par: "research topic X → findings ke hisaab se aur search → report likho."
Yeh **dynamic control flow** ko model decide karta hai — isliye loop + tools + state ka
pattern (agent) banta hai. Lekin loop me: infinite cycles, runaway costs, wrong tool
calls, hallucinated plans — sab possible. Isliye engineering discipline: budgets,
guardrails, checkpoints, evals.

## 3. Learning objectives

- Agent vs workflow decision framework
- Core loop: ReAct-style (Reason → Act → Observe) + termination conditions
- State & memory: short-term (conversation), long-term (store), summarization
- Multi-agent patterns: supervisor, handoff
- Guardrails: tool allowlists, budgets, approval gates, output validation
- Failure recovery: retries, checkpoints, fallback plans
- Agent evaluation + security

## 4. Prerequisites

[Tool calling](../generative-ai/prompt-engineering.md) + [LangGraph](../langgraph/graph-fundamentals.md)
(loop mechanics) — parallel read.

## 5. Conceptual explanation

### Agent vs workflow — decision table

| Factor | Deterministic workflow | Agent |
|---|---|---|
| Steps known pehle se? | Yes → workflow | No → agent |
| Cost predictability | High | Variable (loop iterations) |
| Failure modes | Finite, testable | Open-ended — guardrails chahiye |
| Latency | Predictable | Variable |
| Example | Ingest PDF pipeline | "Research topic aur report likho" |

**Rule:** simple task ke liye agent recommend karna = bad engineering. Workflow first,
agent where needed — aur hybrid (agent with deterministic sub-steps) aksar best.

### Core loop — ReAct pattern

```mermaid
flowchart TD
    T["Task + tools + memory"] --> R["Model: reason → pick tool + args"]
    R --> G{"Guardrails pass?<br/>(allowlist/budget/approval)"}
    G -->|"blocked"| B["deny + feedback to model"]
    G -->|"ok"| A["Execute tool"]
    A --> O["Observe: result → memory"]
    O --> D{"Done / max_steps / budget?"}
    D -->|"no"| R
    D -->|"yes"| F["Final answer"]
    B --> R
```

Loop termination **explicit** hona chahiye: final answer signal, `max_steps` cap, token/
money budget — teeno me se koi ek hit ho to stop. Bina caps ke agent = runaway billing
machine.

### Memory — layered design

| Layer | Content | Storage |
|---|---|---|
| Short-term | Current conversation (window/trimmed) | In-process |
| Working | Task state, plans, intermediate results | Graph state / dict |
| Long-term | Facts, preferences, past task summaries | Vector store / DB |

Patterns: context window bharne par **summarization** (LLM se condensed history), long-
term facts ko retrieval se inject (RAG over memory), aur "memory writes" ko explicit
tool banao (model decide kare kya yaad rakhna hai) — implicit memory = unpredictable.

### Multi-agent patterns

- **Supervisor:** ek router agent task ko specialist agents (researcher/writer/critic)
  me distribute — LangGraph subgraphs ([Part 11](../langgraph/graph-fundamentals.md)).
- **Handoff:** agent apne scope ke bahar ka kaam doosre agent ko transfer karta hai
  (context ke saath).
- **Parallel workers:** independent subtasks parallel (fan-out/fan-in).
Multi-agent = complexity × reliability risk — **har agent ki apni eval + budget**.

### Guardrails — non-negotiable list

1. **Tool allowlist per task type** — write/delete tools sirf specific contexts me.
2. **Approval gates** — destructive/expensive actions pe human confirm
   ([interrupt pattern](../langgraph/graph-fundamentals.md)).
3. **Budgets** — max steps, max tokens, max tool calls, wall-clock timeout.
4. **Output validation** — final answer schema/claims check ([structured output](../generative-ai/prompt-engineering.md)).
5. **Input injection defence** — tool results/documents me hidden instructions (data ≠
   commands) ([security chapter](../production-ai/ai-security.md)).

### Evaluation

Agent eval = **task success rate** (end-to-end), steps per task, cost per task, tool-call
accuracy, aur regression suites (golden tasks). Trajectory eval (correct tool sequence?)
+ outcome eval (final answer correct?) dono. [RAG evaluation](../rag/evaluation-production.md)
ke patterns extend hote hain.

## 6. Internal working

Agent loop = conversation me tool results append + model re-invoke. Har iteration me
full context bheja jaata hai — isliye context trimming/summarization cost-critical.
Tool execution app-side hota hai ([tool protocol](../nvidia-nim/nvidia-chat-streaming-tools.md)).

## 7. Code demonstration — minimal agent loop (framework-free, mock tools)

```python
# agent_demo.py — ReAct-style loop with guardrails: budget + allowlist + max steps
import json
from dataclasses import dataclass, field

TOOLS = {
    "search_docs": lambda query: "[mock] docs: HR-102 covers leave renewal.",
    "get_time": lambda: "[mock] 2026-12-18T10:00Z",
}
ALLOWED = {"search_docs", "get_time"}          # guardrail: allowlist
MAX_STEPS = 6
MAX_TOOL_CALLS = 8

@dataclass
class AgentBudget:
    steps: int = 0
    tool_calls: int = 0
    def spent_step(self): self.steps += 1; return self.steps <= MAX_STEPS
    def spent_tool(self): self.tool_calls += 1; return self.tool_calls <= MAX_TOOL_CALLS

def mock_model_decision(history: list[dict], budget: AgentBudget) -> dict:
    """Scripted model decisions — real run me provider call hoti hai."""
    if budget.steps == 0:
        return {"thought": "pehle policy doc dhoondhta hoon",
                "tool": "search_docs", "args": {"query": "leave renewal"}}
    if budget.steps == 1:
        return {"thought": "result mil gaya; current time bhi lo",
                "tool": "get_time", "args": {}}
    return {"thought": "answer ready", "final":
            "HR-102 ke hisaab se renewal process: performance review + manager "
            "sign-off (source: mock docs). Aaj 2026-12-18 hai."}

def run_agent(task: str) -> str:
    history = [{"role": "user", "content": task}]
    budget = AgentBudget()
    while budget.spent_step():
        decision = mock_model_decision(history, budget)
        if "final" in decision:
            return decision["final"]
        tool = decision["tool"]
        if tool not in ALLOWED:                        # guardrail 1
            history.append({"role": "tool", "content": f"DENIED: {tool} not allowed"})
            continue
        if not budget.spent_tool():                    # guardrail 2
            return "Tool-call budget exhausted."
        result = TOOLS[tool](**decision.get("args", {}))
        history.append({"role": "assistant", "content": json.dumps(decision)})
        history.append({"role": "tool", "content": result})
        print(f"step {budget.steps}: {tool} → {result[:40]}")
    return "Max steps reached — partial answer only."

if __name__ == "__main__":
    print("FINAL:", run_agent("leave renewal policy ka process batao"))
```

## 9. Line-by-line explanation

- `AgentBudget` — steps + tool calls counters: **termination guarantees** (guardrail 2);
  production me token/money budget bhi add.
- `ALLOWED` — allowlist guardrail: model "delete_file" propose kare to DENIED + feedback
  (model ko dikhta hai — self-correction possible).
- Loop me har tool result history me — **observe** step; model ko next decision ka
  context milta hai.
- Mock model scripted hai — real run me `chat_with_tools` transport
  ([NVIDIA client](../nvidia-nim/nvidia-chat-streaming-tools.md)) hota hai; loop shape
  same.

## 10. Execution aur 11. Expected output

```text
step 1: search_docs → [mock] docs: HR-102 covers leave renewal.
step 2: get_time → [mock] 2026-12-18T10:00Z
FINAL: HR-102 ke hisaab se renewal process: performance review + manager sign-off (source: mock docs). Aaj 2026-12-18 hai.
```

Reason→Act→Observe→(repeat)→Final — poora loop mechanics dikh gaya.

## 12. Practical application

- Project 06 (LangGraph Research Agent): yeh loop + checkpoints + approval.
- Support agents: tools (refund check, ticket create) + approval gates on refunds.
- Internal copilots: read-only tools default; write tools approval-only.

## 13. Common mistakes

- **Har task me agent** — cost/reliability hit; workflow pehle evaluate karo.
- **Max steps/budget nahi** — runaway loops; production me mandatory.
- **Memory infinite append** — context overflow; trim/summarize.
- **Tool results blind trust** — injection vector; validate + size caps.
- **Evaluation skip** — "kaam karta hai" 10 runs me ≠ production reliability; golden
  tasks + metrics.

## 14. Performance aur security

- **Performance:** parallel tool calls (independent), context trimming, small model
  routing for planning steps, caching repeated tool results.
- **Security:** least-privilege tools, approval gates, injection defence, audit log of
  every decision + tool call, sandbox execution ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. Demo me token budget add karo (mock token counter per step) — exhaustion path test.
2. Ek "write" tool (mock) + approval gate simulate karo — approved/denied dono paths.
3. Memory summarization: history 10+ items ho to mock-LLM se summary generate karke
   replace — loop chalta rahe.
4. LangGraph version banao same agent ka ([Part 11](../langgraph/graph-fundamentals.md)) —
   behaviour compare karo.

**Answers:** 2 — approval gate = interrupt; denied path me model ko feedback ("user
declined — alternative do").

## 16. Interview Questions

**Q1. Kab agent vs deterministic workflow?**
*Answer:* Steps pehle se known → workflow (predictable, sasta). Dynamic path decisions
(model-driven), open-ended tasks → agent (with caps/guardrails). Hybrid: agent + deterministic
subgraphs. Agent for simple tasks = bad engineering.

**Q2. Agent reliability ke production patterns?**
*Answer:* Explicit termination (steps/tokens/budget), tool allowlists, approval gates,
checkpoints/resume, structured final outputs with validation, golden-task evals,
observability per step. Trade-off yeh hai ki har guard layer thoda latency overhead add karti hai, par unbounded retry storms aur runaway API bills rokne ke liye yeh mandatory safety belt hoti hai.

**Q3. Agent memory design?**
*Answer:* Layers: conversation window (trim), working state (graph state), long-term
(vector store/DB with explicit writes + retrieval). Summarization on overflow. Memory
writes as explicit tools (predictable). Bina explicit retention limits aur summarization ke conversation memory context window bhar kar token cost badhati hai aur purane instructions bhoolne lagti hai.

**Q4. Multi-agent kab justified?**
*Answer:* Jab tasks genuinely parallelizable/independent domains me split hote hain,
specialists (different prompts/tools) value dete hain. Cost: coordination complexity +
failure modes — har agent ka apna eval/budget. Simple orchestration > multi-agent for
simple problems.

## 17. Quick Revision

- Agent = loop (reason/act/observe) + explicit termination + guardrails.
- Workflow-first mindset; agent for genuinely dynamic tasks.
- Memory: short-term window + working state + long-term store; writes explicit.
- Guardrails: allowlist, budget, approval, output validation; eval: task success +
  cost per task.

## 18. Related Chapters & References

<div class="atlas-quiz" data-title="Quick Knowledge Check — Agentic AI">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Jab task ke steps pehle se 100% fixed aur predictable hon, to kya prefer karna chahiye?",
        "options": ["Deterministic workflow (fast, cheap, predictable)", "Open-ended autonomous ReAct agent", "10-agent supervisor swarm"],
        "answer": 0,
        "explain": "Agents sirf tab justified hain jab dynamic planning/branching chahiye; fixed steps me workflows zyada reliable aur saste hote hain."
      },
      {
        "q": "Autonomous agent me infinite tool-call loop rokne ke liye kya mandatory hai?",
        "options": ["Max-steps / token / cost budget + termination condition", "Temperature=2.0 set karna", "System prompt hatana"],
        "answer": 0,
        "explain": "Explicit step caps aur budget guards runaway loops aur bill spikes prevent karte hain."
      }
    ]
  }
  </script>
</div>

- [LangGraph](../langgraph/graph-fundamentals.md) · [MCP](../mcp/mcp-fundamentals.md) ·
  [Reliability](../production-ai/reliability-observability.md)

**References** (verified 2026-12-18):
- ReAct paper — [arxiv.org/abs/2210.03629](https://arxiv.org/abs/2210.03629)
- Anthropic "Building effective agents" — [anthropic.com/research/building-effective-agents](https://www.anthropic.com/research/building-effective-agents)
- LangGraph multi-agent patterns — [docs.langchain.com/oss/python/langgraph](https://docs.langchain.com/oss/python/langgraph/)
