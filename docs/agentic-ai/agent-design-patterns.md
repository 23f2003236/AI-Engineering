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

## Flashcard Interview Q&As (Deep Review)

**Q2. Router vs Tool-Use Agent me latency, determinism, aur cost ka fundamental difference kya hai?**
*Answer:* Router ek single fast classification step me known fixed branch select karta hai (`1 LLM call`), jabki Tool-Use Agent loop observation ke baad dynamically iterative planning karta hai (`2–10x` latency/cost). `[tags: agents, architecture]`

**Q3. Evaluator-Optimizer (Reflection) pattern kab genuinely score badhata hai aur kab sirf cost double karta hai?**
*Answer:* Code synthesis, SQL checking, ya strict tone compliance jahan deterministic compiler/linter/rubric feedback ho wahan reflection heavily helps; open-ended facts bina new search evidence ke sirf style polish aur extra cost add karta hai. `[tags: agents, patterns]`

**Q4. Orchestrator-Workers pattern static Parallelization se kis case me better hota hai?**
*Answer:* Static parallelization fixed N subtasks run karta hai (e.g., always summarize 3 sections), jabki Orchestrator dynamically input dekh kar decide karta hai kitne aur kaunse specialized workers launch karne hain before synthesis. `[tags: agents, patterns]`

**Q5. Plan-and-Execute agents long multi-file coding tasks me pure ReAct loop se kyun jeet-te hain?**
*Answer:* Explicit upfront plan dependencies aur progress trackable banata hai, worker sub-calls chhote fast model par parallel chal sakte hain, aur poori history har planning step par bloat nahi hoti. `[tags: agents, planning]`

**Q6. Circuit breaker + budget guardrails autonomous agents me infinite loops aur billing shocks kaise roktein hain?**
*Answer:* Hard limits lagao: `max_iterations`, `max_wall_clock_sec`, `max_total_tokens`, aur consecutive identical-tool-call detector jo loop detect hote hi force-terminate karke best partial state aur clear fallback summary user ko return kare. `[tags: agents, reliability]`

**Q7. Read-vs-Write tool segregation agent design ko safer aur testable kaise banata hai?**
*Answer:* Read tools freely auto-execute hote hain jabki mutating/external tools HITL `interrupt()` ya deterministic policy validator ke peeche jaate hain, jisse evaluation suites bina side-effect mocks ke chal sakein. `[tags: agents, security]`
