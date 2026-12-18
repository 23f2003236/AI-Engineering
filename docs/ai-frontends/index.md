---
title: Part 23 — AI Frontends & Interactive Demos
description: Shipping Gradio/Streamlit portfolio demos on Hugging Face Spaces and building a zero-framework streaming SSE chat UI in JavaScript.
tags: [ai-frontends, fastapi, streaming]
---

# 🖥️ Part 23 — Frontends & Live Demos for AI Apps

## Why This Part Matters
Recruiters aur hiring managers sirf GitHub par Python folders nahi dekhte — jab tum apne RAG system, agent, ya API gateway ka **clickable live demo** share karte ho, tumhara portfolio turant 90% applicants se aage nikal jaata hai. Saath hi, production AI web apps me smooth **token-by-token streaming (SSE)**, markdown/code rendering, citation chips, abort button (`AbortController`), aur XSS sanitization build karna har full-stack AI engineer ki real daily skill hai.

## Prerequisites & Time Estimate
- **Prerequisites:** [Part 08 — FastAPI AI APIs](../fastapi/ai-apis-fastapi.md) aur basic HTML/CSS/JavaScript familiarity.
- **Estimated Study Time:** 5–7 hours (Gradio/Streamlit Space demo + Vanilla JS SSE client wiring).

## Complete Chapter Map

| Chapter | Kya Seekhoge | Core Outcome |
|---|---|---|
| [Gradio, Streamlit & Hugging Face Spaces](gradio-streamlit-hf-spaces.md) | 20-line chat/RAG prototypes, file upload UIs, Space secrets (`HF Spaces`), `ATLAS_MOCK` fallback | Free live hosted demo link for resume & GitHub |
| [Streaming Chat UI (`fetch` + SSE Parser)](streaming-chat-ui-js.md) | `ReadableStream` + `TextDecoder` chunk buffering, `AbortController`, auto-scroll, safe DOM rendering | Production-grade zero-framework chat frontend |

## Projects This Part Feeds
- [Project 02 — NVIDIA Gateway](../projects/02-nvidia-gateway.md) & [Project 03 — Document RAG Assistant](../projects/03-document-rag.md): Backend `/v1/chat/stream` aur `/v1/ask` endpoints ko live browser UI aur Gradio/HF Spaces demo se connect karna.
- [Project 08 — Capstone](../projects/08-ai-capstone.md): End-to-end user-facing assistant with citations aur stream stop control.

## Common Mistakes Beginners Make
1. **`EventSource` ko POST endpoints par use karna:** Browser ka native `EventSource` sirf `GET` requests aur no custom headers support karta hai! Auth headers (`X-API-Key` / `Bearer`) aur JSON chat history ke liye `fetch()` + `response.body.getReader()` mandatory hai.
2. **LLM output `innerHTML` me blindly inject karna:** Agar untrusted PDF ya web search se `<script>` / `onerror=` markup aaya aur tumne unsanitized `innerHTML` chalaya, to **Stored/Reflected XSS** ho jaata hai!
3. **Partial SSE frames handle na karna:** Network TCP packet ek JSON line ko do `read()` chunks me kaat sakta hai — line buffer (`\n\n`) split parsing ke bina `JSON.parse` crash hota hai.

## 5-Question Self-Check
1. LLM token streaming ke liye `fetch().body.getReader()` native `EventSource` se kab aur kyun better hota hai?
2. Agar TCP chunk me `data: {"delta": "hel` aur agle chunk me `lo"}\n\n` aaye, to SSE parser ko buffer kaise rakhna chahiye?
3. Stop Generation button dabane par frontend aur FastAPI backend dono resources kaise bachate hain (`AbortController`)?
4. Portfolio showcase ke liye Gradio vs Streamlit vs Vanilla JS/React kab choose karte hain?
5. Hugging Face Spaces deploy karte waqt `NVIDIA_API_KEY` kahan aur kaise store karte hain?

**Shuru karo:** [Gradio, Streamlit & HF Spaces →](gradio-streamlit-hf-spaces.md)
