---
title: Evaluating AI Agents (Trajectory & Outcome)
description: Measuring agent task completion, tool-selection accuracy, step efficiency, cost-per-success, and sandboxed regression suites.
tags: [agents, evals, testing]
status: evergreen
difficulty: intermediate
---

# 📏 Agent Evals — Trajectory, Outcome & Cost-per-Success

## 1. Problem Pehle
RAG me sirf final answer check karna kaafi ho sakta hai, lekin agent ne galat answer diya ya **6 unnecessary tool calls karke ₹50 kharch kar diye** — yeh sirf trajectory evaluation se dikhta hai!

## 2. Three Dimensions of Agent Evals
1. **Outcome / Final State:** Kya goal achieve hua (e.g. unit test pass, DB state exact match, correct refusal)?
2. **Trajectory (Tool Sequence):** Kya sahi tool sahi arguments ke saath call hua (`expected_tools` subset/order)?
3. **Efficiency & Safety:** Steps taken, total tokens, latency, aur zero policy violations!

```mermaid
flowchart LR
    Case["Eval Task + Mock Environment"] --> Agent["Run Agent"]
    Agent --> Out["1. Outcome Check"]
    Agent --> Traj["2. Tool Trajectory Match"]
    Agent --> Cost["3. Steps & Cost Budget"]
```

## 3. Hands-on Code (Deterministic Trajectory + Outcome Evaluator)

```python
def score_agent_run(expected_tools: list[str], actual_tools: list[str], final_ok: bool, max_steps: int = 5) -> dict:
    traj_recall = len(set(expected_tools) & set(actual_tools)) / max(1, len(set(expected_tools)))
    within_budget = len(actual_tools) <= max_steps
    return {"outcome_ok": final_ok, "tool_recall": round(traj_recall, 2), "within_budget": within_budget}

if __name__ == "__main__":
    print(score_agent_run(["lookup_order", "search_policy"], ["lookup_order", "search_policy"], True))
```

## 4. Interview Q&A

**Q1. Agent trajectory eval strict exact-match kyun brittle hota hai?**
*Answer:* Valid paths kai ho sakte hain (e.g. tool A pehle ya tool B pehle); isliye *unordered required tool coverage* + *final environment state check* zyada robust metric hota hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Agent Evals Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Agent evals me final answer ke alawa tool trajectory aur step count kyun track karte hain?",
        "options": ["Correct answer lucky loop/expensive redundant tool calls ke baad bhi aa sakta hai", "Trajectory token count zero karta hai", "Databases trajectory require karte hain"],
        "answer": 0,
        "explain": "Cost-per-success aur efficiency check karne ke liye steps aur tool calls track karna zaroori hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Evals Driven Development](../production-ai/evals-driven-development.md) · [Project 05](../projects/05-langchain-app.md) · [Project 06](../projects/06-langgraph-agent.md)

## Flashcard Interview Q&As (Deep Review)

**Q2. Agent evaluation me Final-State Outcome vs Trajectory Match vs Step Efficiency metrics alag kyun rakhte hain?**
*Answer:* Agent lucky path se wrong 12 tool steps chalakar bhi sahi answer de sakta hai; trajectory efficiency aur valid tool arguments verify karne se latent regressions aur cost bugs release se pehle pakde jaate hain. `[tags: evals, agents]`

**Q3. Non-deterministic tool-calling agents par flaky CI tests stabilize karne ka best engineering pattern kya hai?**
*Answer:* Unit/CI gates me deterministic recorded mock tool responders + trajectory invariants (required tools called, `steps <= N`, zero forbidden calls) assert karo, aur live model sweeps statistical pass@k rate par track karo. `[tags: evals, testing]`

**Q4. Simulated User harnesses multi-turn conversational agents ko kaise test karte hain?**
*Answer:* Ek LLM persona script ('impatient billing user who forgets order ID') 4–6 turns chat karke check karta hai ki agent clarifying questions puchta hai, HITL gate trigger karta hai, aur loop me nahi phansta. `[tags: evals, agents]`

**Q5. Pass@k vs Pass^k (Pass-hat-k) metrics enterprise reliability batane me kya alag signal dete hain?**
*Answer:* `pass@k` batata hai kya agent k attempts me kam se kam ek baar succeed hua (research exploration), jabki `pass^k` check karta hai kya woh har baar consistently k/k runs pass karta hai — production automation ko high `pass^k` chahiye. `[tags: evals, reliability]`

**Q6. Agent failure taxonomy logs me kaunse root categories tag karni chahiye?**
*Answer:* Planning error, wrong tool picked, malformed tool arguments, retrieval miss, tool upstream error, aur refusal/policy violation alag tag karne se engineering team exact bottleneck fix karti hai instead of random prompt tweaks. `[tags: evals, observability]`
