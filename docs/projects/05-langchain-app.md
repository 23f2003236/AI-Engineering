---
title: Project 05 — LangChain 1.x Application
tags: [projects, langchain, agents]
status: evergreen
difficulty: intermediate
---

# 🛠️ Project 05 Walkthrough — LangChain 1.x Support Agent

**Folder:** `projects/05-langchain-application/` · **Tests:** `6 passed` (verified on `langchain 1.7.0`)

## Architecture & File Tour
- `src/atlas_langchain/mock_model.py` — custom `DeterministicAtlasChatModel(BaseChatModel)` implementing `bind_tools`, `_stream`, and `with_structured_output`.
- `src/atlas_langchain/tools.py` — `@tool` functions with strict `Literal` enum validation (`lookup_order`, `search_policy`, `create_support_ticket`).
- `src/atlas_langchain/agent.py` — built with current `langchain.agents.create_agent` (zero deprecated `AgentExecutor` / `LLMChain`).
- `src/atlas_langchain/callbacks.py` — `AtlasTraceCallback` capturing LLM and tool event telemetry.

## Copyable Resume Bullet
- *Developed a LangChain 1.x support assistant using `create_agent`, `Literal`-validated `@tool` schemas, Pydantic structured ticket triage, and custom `BaseCallbackHandler` tracing with a deterministic `BaseChatModel` test harness.*

## Interview Q&A
**Q1. `AgentExecutor` ke bajaye `create_agent` kyun use kiya?**
*Answer:* LangChain 1.x me `AgentExecutor` legacy hai; `create_agent` internally compiled LangGraph state machine return karta hai jo streaming aur state handling natively support karta hai.

**Related:** [Projects Catalog](index.md) · [LangChain Core](../langchain/core-concepts.md)
