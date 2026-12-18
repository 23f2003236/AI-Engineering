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
*Answer:* Hamesha single agent / deterministic workflow se start karo; multi-agent sirf tab justify hota hai jab distinct toolsets/prompts hon aur golden-set eval measurable lift dikhaye. Har extra sub-agent handoff context-loss ('telephone game') aur token overhead badhata hai — isliye tools/prompt split pehle try karo before spawning separate agents.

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

## Flashcard Interview Q&As (Deep Review)

**Q2. Supervisor vs Network (Peer-to-Peer Swarm) multi-agent topology me debuggability aur latency ka trade-off kya hai?**
*Answer:* Supervisor central router clear audit trail aur policy enforcement deta hai par har hop supervisor LLM call add karta hai; peer handoffs fast direct transitions dete hain par cycles debug karna hard hota hai. `[tags: langgraph, multi-agent]`

**Q3. LangGraph `Command(goto='agent_b', update={...})` pattern normal conditional edges se cleaner kab hota hai?**
*Answer:* Jab ek hi node ko state update karne **aur** simultaneously decide karne ki zaroorat ho ki next node kaunsa chalega (`handoff tool` + state delta) bina duplicate routing boilerplate likhe. `[tags: langgraph, architecture]`

**Q4. Subgraph isolation parent state se sub-agent internal scratchpad kaise hide karta hai?**
*Answer:* Sub-agent ke internal tool-trial messages private subgraph state schema me reh kar sirf concise final report parent state ko return karte hain, jisse parent context bloat aur token waste dramatically ghat jaate hain. `[tags: langgraph, state]`

**Q5. Parallel fan-out (`Send()` API) map-reduce research workflows me kaise kaam karta hai?**
*Answer:* `Send('worker', {'subtopic': t})` dynamically runtime list ke har element ke liye independent parallel worker branch spawn karta hai aur reducer sab results ko synthesizer node me collect karta hai. `[tags: langgraph, concurrency]`

**Q6. Multi-agent loop me `recursion_limit` exceed hone par `GraphRecursionError` crash se kaise bachte hain?**
*Answer:* State me explicit `step_count` aur `max_steps` track karke `max_steps - 1` par conditional edge ko `graceful_fallback` synthesizer node par route karo taaki user ko honest partial synthesis mile instead of 500 crash. `[tags: langgraph, reliability]`

**Q7. HITL `interrupt()` node ke andar external email/payment call interrupt ke **baad** hi kyun likhna chahiye?**
*Answer:* Jab `Command(resume=...)` call hota hai toh interrupted node function shuru se re-execute hota hai; interrupt se pehle likha side-effect dubara trigger hokar duplicate action ya cost create kar dega. `[tags: langgraph, hitl]`

**Q8. Human approval UI me `interrupt()` edit flow (`reject` / `edit args`) state ko safely kaise modify karta hai?**
*Answer:* `interrupt()` se returned dict (`{'action': 'edit', 'args': ...}`) read karke node edited tool payload verify aur re-validate karta hai using Pydantic before dispatching tool execution. `[tags: langgraph, hitl]`

**Q9. Production LangGraph API me durable pause across hours (`interrupt`) ke liye timeout aur cleanup kaise manage karte hain?**
*Answer:* Pending `thread_id` records ko expiry timestamp aur status table me track karke stale unapproved threads ko expire/archive karo taaki Postgres checkpoint storage unbounded grow na ho. `[tags: langgraph, operations]`

**Q10. Multi-agent evaluation me final answer pass hone ke bawajood trajectory metrics track karna kyun zaroori hai?**
*Answer:* Sub-agents ping-pong handoffs me 8 redundant LLM calls karke lucky final answer de sakte hain; step count, wrong-agent routing rate, aur token spend regression gates inefficiency pakadte hain. `[tags: langgraph, evals]`
