---
title: Multi-Agent Architectures & Coordination
description: Designing supervisor, hierarchical, pipeline, and parallel fan-out multi-agent systems with failure isolation and idempotency.
tags: [agents, langgraph, system-design]
status: evergreen
difficulty: advanced
---

# 🏗️ Multi-Agent Architectures — Coordination, Isolation & Failures

## 1. Problem Pehle
Multi-agent demos Twitter par cool dikhte hain, lekin production me unme **3× latency**, **5× token spend**, aur **debugging nightmares** aate hain agar coordination boundaries unclear hon! Senior architect tabhi multi-agent banata hai jab clear parallel/specialist roles hon.

## 2. Core Topologies & Contracts
- **Parallel Fan-Out / Map-Reduce:** 3 independent research workers parallel search karein → aggregator merge kare (latency = slowest worker, sum nahi!).
- **Supervisor + Typed Handoffs:** Structured handoff payload (`target_agent`, `task_brief`, `budget_remaining`) — poore 50-turn raw chat history forward mat karo!
- **Idempotent Side Effects:** Agar agent retry kare to `idempotency_key` tool gateway par duplicate ticket/email create hone se rokta hai.

```mermaid
flowchart TB
    Sup["Coordinator (Budget=10 steps)"] --> W1["Worker 1: Docs"]
    Sup --> W2["Worker 2: Metrics"]
    Sup --> W3["Worker 3: Security"]
    W1 & W2 & W3 --> Agg["Synthesizer + Schema Gate"]
```

## 3. Hands-on Code (Idempotent Tool Dispatch)

```python
SEEN_KEYS: dict[str, str] = {}

def idempotent_create_ticket(idempotency_key: str, title: str) -> str:
    if idempotency_key in SEEN_KEYS:
        return SEEN_KEYS[idempotency_key] + " (cached-idempotent)"
    res = f"CREATED:{title}"
    SEEN_KEYS[idempotency_key] = res
    return res

if __name__ == "__main__":
    print(idempotent_create_ticket("req-42-step-3", "Fix 429 spike"))
    print(idempotent_create_ticket("req-42-step-3", "Fix 429 spike"))
```

## 4. Interview Q&A

**Q1. Multi-agent debugging me sabse important observability primitive kya hai?**
*Answer:* Distributed trace tree (`trace_id` + `parent_span_id`) jo har agent handoff, tool call, token cost, aur state snapshot link kare. Iske saath step latency, token spend, aur retry reason log karne se exact failure node isolate hota hai instead of guessing poori conversation me.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Multi-Agent Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Retry ke dauran agent ek hi support ticket 2 baar create na kare iske liye kya pattern lagate hain?",
        "options": ["Tool gateway par idempotency_key deduplication", "Temperature=0.9", "Sleeping 10 seconds"],
        "answer": 0,
        "explain": "Idempotency keys guarantee at-most-once side effects across network retries."
      }
    ]
  }
  </script>
</div>

**Related:** [Multi-Agent LangGraph](../langgraph/multi-agent-patterns.md) · [AI System Designs II](../system-design/ai-system-designs-2.md)
