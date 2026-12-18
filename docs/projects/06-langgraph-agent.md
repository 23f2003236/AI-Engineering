---
title: Project 06 — LangGraph Research Agent
tags: [projects, langgraph, agents]
status: evergreen
difficulty: advanced
---

# 🛠️ Project 06 Walkthrough — Stateful LangGraph Research Agent

**Folder:** `projects/06-langgraph-agent/` · **Tests:** `4 passed` (verified on `langgraph 1.3.4`)

## Architecture & File Tour
- `src/atlas_langgraph/state.py` — `ResearchState` using `add_messages` and `operator.add` reducers + `ResearchReport` Pydantic schema.
- `src/atlas_langgraph/graph.py` — `StateGraph` with `plan -> research (loop + retry) -> draft/fallback_draft -> human_approval (interrupt()) -> finalize`.
- `src/atlas_langgraph/tools.py` — `LocalResearchToolbox` with fault-injection (`fail_first_n_calls`) to verify retry & fallback paths deterministically!

## Copyable Resume Bullet
- *Architected a stateful LangGraph research agent featuring `InMemorySaver` checkpointing, fault-tolerant retry/fallback routing, `interrupt()` / `Command(resume=...)` human-in-the-loop approval & revision loops, and structured `ResearchReport` synthesis.*

## Interview Q&A
**Q1. Retry budget exhaust hone par graph crash kyun nahi hota?**
*Answer:* Conditional edge `route_after_research` `attempts > max_retries` check karke `fallback_draft` node par route karti hai, jo available evidence se degraded low-confidence report banata hai.

**Related:** [Projects Catalog](index.md) · [Human-in-the-Loop](../langgraph/human-in-the-loop.md)
