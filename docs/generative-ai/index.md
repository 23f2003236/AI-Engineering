---
title: Part 06 — Generative AI Engineering
---

# Part 06 — Generative AI Engineering

**Is part ka mission:** Part 05 me LLM ko *samjha*; ab use *engineer* karte hain. LLM API
integrations likhna (HTTP shape, streaming, errors, cost), prompts ko engineering artefact
banana (templates, versioning, evaluation), structured output lena, aur multimodal basics —
yahi generative AI engineering ka daily kaam hai.

## Is part ke chapters

| Chapter | Kya seekhoge |
|---|---|
| [LLM API Fundamentals](llm-api-fundamentals.md) | Messages/roles, OpenAI-compatible shape, streaming, token usage, errors/retries/timeouts, rate limits, cost |
| [Prompt Engineering](prompt-engineering.md) | System prompts, zero/few-shot, templates, structured outputs, tool calling, prompt versioning + evaluation |

## Is part ke baad tumhe kya hona chahiye

1. Kisi bhi OpenAI-compatible provider (NVIDIA included) ke saath chat + streaming client likho.
2. 429/401/timeout/5xx ko **handled** karo — retry with backoff, honest errors.
3. Structured (JSON) output reliably nikaalo — schema + validation + repair loop.
4. Prompt ko version-controlled artefact samjho — eval set ke bina prompt change = blind change.

## Big picture: kya integration problem hai?

```mermaid
flowchart LR
    APP["Your app"] -->|"messages + params"| API["LLM Provider API<br/>(OpenAI-compatible)"]
    API -->|"SSE stream / JSON"| APP
    APP --> VAL["Validate + retry + fallback"] --> STORE["History + usage logs"]
```

Yeh "simple POST" dikhne wala flow me engineering depth hai: streaming parsers, error
taxonomies, token accounting, prompt lifecycle. Dono chapters isi flow ko solid karte hain.

**Shuru karo:** [LLM API Fundamentals →](llm-api-fundamentals.md)
