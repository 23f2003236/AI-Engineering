---
title: Multi-Agent Patterns in LangGraph
description: Supervisor vs Swarm/Handoff vs Subgraph architectures, context view scoping, and preventing multi-agent loops.
tags: [langgraph, agents]
status: evergreen
difficulty: advanced
---

# 🤖 Multi-Agent Patterns — Supervisor, Subgraphs & Handoffs

## 1. Problem Pehle
Ek single prompt ko 20 tools + 5 unrelated personas dene se tool-selection accuracy gir jaati hai. Jab domain boundaries clear hon (e.g. `Researcher` vs `SQL Analyst` vs `Writer`), tab specialized subgraphs/agents ko **Supervisor** ya **Handoff** graph me compose karte hain.

## 2. Three Proven Topologies
1. **Supervisor + Workers:** Central supervisor node decide karta hai agla worker (`researcher` / `coder` / `FINISH`); sab workers result supervisor ko return karte hain.
2. **Swarm / Handoff:** Active agent tool call se control directly peer agent ko handoff karta hai.
3. **Hierarchical Subgraphs:** Har agent apna independent compiled `StateGraph` hai jise parent graph ek node ki tarah call karta hai (**best for clean context isolation**!).

```mermaid
flowchart TB
    Sup["Supervisor Node"] -->|"research"| R["Subgraph: Researcher"]
    Sup -->|"analyze"| A["Subgraph: Analyst"]
    R & A -->|"summary only"| Sup
    Sup -->|"done"| END((END))
```

## 3. Production Guardrail: Handoff Caps & Context Views
- **Max Handoffs:** State me `hops: int` rakho (`max_hops = 6`) taaki Supervisor ↔ Worker ping-pong infinite bill na banaye!
- **Per-Agent Context View:** Worker subgraph ko poore 100-message transcript ke bajaye sirf apna clean `task` string pass karo.

## 4. Interview Q&A

**Q1. Single agent vs Multi-agent architecture kab choose karna chahiye?**
*Answer:* Hamesha single agent / deterministic workflow se start karo; multi-agent sirf tab justify hota hai jab distinct toolsets/prompts hon aur golden-set eval measurable lift dikhaye.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Multi-Agent LangGraph Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Multi-agent supervisor loop me infinite ping-pong cost spike rokne ka mandatory guard kya hai?",
        "options": ["State me max_hops / step budget cap enforce karna", "Temperature=1.5 set karna", "Checkpointer delete karna"],
        "answer": 0,
        "explain": "Explicit hop/budget caps force graceful termination or escalation when agents loop."
      }
    ]
  }
  </script>
</div>

**Related:** [Multi-Agent Architectures](../agentic-ai/multi-agent-architectures.md) · [AI System Designs II](../system-design/ai-system-designs-2.md)
