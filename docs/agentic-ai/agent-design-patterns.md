---
title: Agent Design Patterns (ReAct, Plan-Execute, Reflection)
description: Comparing deterministic workflows vs ReAct, Plan-and-Execute, Reflection/Critic, and Routing agent patterns.
tags: [agents, langgraph]
status: evergreen
difficulty: intermediate
---

# 🧠 Agent Design Patterns — Workflows, ReAct, Plan-Execute & Reflection

## 1. Problem Pehle
Har task par blind autonomous `ReAct` loop chala dena slow aur flaky hota hai. Anthropic's engineering guidance ke hisaab se: **sabse simple composable pattern use karo** jo task reliably solve kar de!

## 2. Five Proven Patterns
1. **Prompt Chaining / Workflow:** Known fixed steps (`Extract -> Validate -> Format`) — **default choice**!
2. **Routing:** Classify intent (`Billing` vs `Tech` vs `RAG`) → specialized prompt/model.
3. **ReAct Loop:** Reason → Tool Call → Observation → Repeat (open-ended research/debugging).
4. **Plan-and-Execute:** Planner creates task list once → cheaper executor completes steps → replan if blocked (reduces LLM calls vs ReAct!).
5. **Evaluator-Optimizer (Reflection):** Generator writes code/answer → Critic checks rubric/tests → feedback loop (max 2–3 retries).

```mermaid
flowchart LR
    Task["Incoming Task"] --> D{"Fixed Steps?"}
    D -->|"Yes"| WF["Deterministic Workflow (Best Default)"]
    D -->|"No: Open-Ended"| PE["Plan-and-Execute / ReAct + Step Cap"]
    PE --> Ref["Evaluator / Critic Gate"]
```

## 3. Hands-on Code (Plan-and-Execute Mini Engine)

```python
def execute_plan(goal: str) -> list[str]:
    steps = [f"search:{goal}", f"verify:{goal}", f"summarize:{goal}"]
    results = []
    for idx, step in enumerate(steps, 1):
        results.append(f"Step {idx} [{step}] -> OK")
    return results

if __name__ == "__main__":
    print("\n".join(execute_plan("RAG latency")))
```

## 4. Interview Q&A

**Q1. Plan-and-Execute agent vs ReAct agent me cost/latency difference kya hai?**
*Answer:* ReAct har tool call ke baad poore context par bada reasoning LLM call karta hai; Plan-and-Execute ek baar plan banata hai aur execution chhote/fast model se kara sakta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Agent Patterns Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Jab code generation output ko test suite run karke auto-fix karwana ho to kaunsa agent pattern fit hota hai?",
        "options": ["Evaluator-Optimizer (Reflection loop)", "Zero-shot single pass", "Pure K-Means clustering"],
        "answer": 0,
        "explain": "Test feedback acts as the evaluator driving bounded iterative refinement."
      }
    ]
  }
  </script>
</div>

**Related:** [Agent Fundamentals](agent-fundamentals.md) · [LangGraph](../langgraph/graph-fundamentals.md) · [Multi-Agent Architectures](multi-agent-architectures.md)
