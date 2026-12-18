---
title: AI Engineer Interview Guide
---

# AI Engineer Interview Guide — Rounds, Question Bank, Strategy

## 1. Introduction

AI Engineer interviews typically: **(1) screening call, (2) coding round, (3) AI/LLM
conceptual round, (4) system design round, (5) behavioural/managerial.** Yeh guide har
round ki strategy + question bank deta hai — book ke chapters ke Interview Questions
sections isi ka source material hain.

## 2. Coding round strategy

- Python fluency expect hoti hai: dict/set idioms, heapq, deque, comprehensions —
  bina dekhe likho ([DSA module](../dsa/index.md)).
- Interview script: problem paraphrase → brute force → bottleneck → pattern → edges →
  code → complexity justify ([patterns chapter](../dsa/complexity-and-patterns.md)).
- Practical coding bhi aata hai: "parse this log format", "implement rate limiter",
  "deduplicate these records" — data manipulation fluency matter karti hai.
- **AI-specific coding:** JSON validation loops, retry wrappers, simple RAG retrieval
  function — [chapters me implemented patterns](../generative-ai/llm-api-fundamentals.md)
  revise karo.

## 3. AI/LLM conceptual round — question bank

### Fundamentals

1. **Transformer attention explain karo** → Q/K/V, scaled dot-product, multi-head
   ([transformers](../deep-learning/transformers.md)).
2. **Temperature kya karta hai internally?** → softmax scaling; distribution sharpness
   ([probability](../mathematics/probability-statistics.md)).
3. **Tokens/context window ke practical constraints?** → cost, KV-cache memory,
   attention dilution ([LLM fundamentals](../deep-learning/llm-fundamentals.md)).
4. **GIL aur async ka relation?** → I/O-bound vs CPU-bound ([async](../python/async-concurrency.md)).

### Applied AI

5. **RAG pipeline end-to-end explain karo** → ingestion + retrieval + generation +
   citations ([RAG intro](../rag/rag-introduction.md)).
6. **RAG vs fine-tuning?** → knowledge vs behaviour; update speed; citations
   ([decision table](../rag/rag-introduction.md)).
7. **Chunking strategies aur tradeoffs?** → recursive/sentence/parent-child; size tuning
   via metrics ([chunking](../rag/ingestion-chunking.md)).
8. **RAG quality kaise measure karte ho?** → retrieval metrics + faithfulness/eval
   ([evaluation](../rag/evaluation-production.md)).
9. **Hybrid search kya hai?** → dense+BM25+RRF+rerank
   ([advanced retrieval](../rag/advanced-retrieval.md)).
10. **Hallucination mitigate kaise karte ho?** → grounding, citations, structured
    outputs, eval ([LLM fundamentals](../deep-learning/llm-fundamentals.md)).
11. **Prompt injection se kaise bachte ho?** → layered defence; tool allowlists;
    approval gates ([security](../production-ai/ai-security.md)).
12. **Agent kab banate ho vs workflow?** → decision framework
    ([agents](../agentic-ai/agent-fundamentals.md)).
13. **MCP kya solve karta hai?** → N+M integration; tools/resources/prompts
    ([MCP](../mcp/mcp-fundamentals.md)).
14. **LLM API errors ka production handling?** → timeout/retry/backoff/breaker/fallback
    ([resilience](../production-ai/reliability-observability.md)).
15. **Cost optimisation levers?** → routing, caching, trimming, batching.

### Answer discipline

Structure: **1-line definition → mechanism (2–3 lines) → example/tradeoff**. Rambling =
negative signal. "Mujhe exact nahi pata, lekin reasoning yeh hogi..." — honest + reasoned
> bluff.

## 4. System design round

Delivery script ([Part 17](../system-design/index.md)): clarify → estimate → high-level
diagram → deep dive → bottlenecks → tradeoffs. AI designs ([worked designs](../system-design/ai-system-designs.md))
practice karo — ChatGPT-clone aur RAG-system top 2 most-asked. Numbers ready rakho:
QPS math, token math, cost math.

## 5. Behavioural round

- **STAR format** (Situation-Task-Action-Result) — 5–6 prepared stories.
- AI Engineer specific: ek production incident (debugging story), ek evaluation-driven
  decision, ek tradeoff jo tumne document kiya, ek learning story (kit jo implement kiya
  — Projects).
- Honesty policy: joothe project claims long-term me pakde jaate hain — apne **actual**
  ([projects](../projects/index.md)) ka deep knowledge rakho.

## 6. Resume/portfolio checklist

- 2–3 real repos: tests, README with architecture diagram, CI badge, mock mode.
- Numbers on resume: "retrieval recall 0.62→0.84 via hybrid+rerank (golden set n=80)"
  — measurable outcomes.
- Tech stack honest: jo likha hai wo justify kar sako depth me.
- Book/blog/talks = bonus signals.

## 7. One-week intensive prep plan

| Day | Focus |
|---|---|
| 1 | Python + async + API internals ([Part 02](../python/index.md), [08](../fastapi/index.md)) |
| 2 | LLM internals + decoding + tokens ([Part 05](../deep-learning/index.md)) |
| 3 | RAG full module revision + apna RAG demo chalao ([Part 09](../rag/index.md)) |
| 4 | Agents/LangGraph/MCP ([Parts 10–13](../langchain/index.md)) |
| 5 | DSA patterns + 6 problems timed ([Part 16](../dsa/index.md)) |
| 6 | System designs ×3 walkthroughs ([Part 17](../system-design/index.md)) |
| 7 | Mock: 1 coding + 1 design + behavioural STARs; weaknesses list |

## 8. Red flags to avoid

- Framework buzzwords bina internals ("humne LangChain use kiya" — kya aur kyun?).
- Evaluation ke bina quality claims.
- "Model training" overclaim jab integration ka kaam tha.
- Salary/negotiation me research skip (market bands dekho).

## 9. Quick Revision

- Rounds: coding (patterns) + conceptual (question bank) + design (script) + STAR.
- Answers: definition → mechanism → tradeoff; honest uncertainty.
- Portfolio: real repos + measurable outcomes.

## 10. Related Chapters & References

- Har chapter ka Interview Questions section = source bank.
- [Projects](../projects/index.md) — portfolio material.

**References** (verified 2026-12-18): interview prep patterns general engineering sources
— [system-design-primer](https://github.com/donnemartin/system-design-primer),
[tech-interview-handbook](https://github.com/yangshun/tech-interview-handbook)
