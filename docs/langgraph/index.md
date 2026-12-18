---
title: Part 11 — LangGraph
---

# Part 11 — LangGraph

**Is part ka mission:** LangGraph AI workflows ke liye graph-based orchestration hai —
state, nodes, edges, conditional branching, checkpointing, human-in-the-loop. Jab workflow
simple linear chain se aage badhta hai (loops, retries, approvals, multi-agent), LangGraph
wahan ka standard tool ban chuka hai — aur `create_agent` bhi andar LangGraph use karta
hai.

## Chapter

[LangGraph Fundamentals](graph-fundamentals.md) — state/reducers, nodes/edges/conditional
edges, tool nodes, checkpointing/persistence, interrupts (human approval), streaming,
subgraphs, multi-agent patterns, error recovery, testing.

## Is part ke baad tumhe kya hona chahiye

1. State schema + reducers ka design samajhna (append vs overwrite).
2. Conditional edges se branching + loops banana.
3. Checkpointer + thread IDs se durable execution samajhna.
4. Human-in-the-loop interrupts implement karna.
5. Deterministic workflow vs agent ka decision justify karna.

**Shuru karo:** [LangGraph Fundamentals →](graph-fundamentals.md)
