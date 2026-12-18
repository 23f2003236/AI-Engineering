---
title: Part 07 — NVIDIA API & NIM Engineering
---

# Part 07 — NVIDIA API & NIM Engineering

**Is part ka mission:** NVIDIA **build.nvidia.com** (NIM / API Catalog) is book ka primary
model provider hai — kyunki catalogue diverse hai (Llama, Mistral, Nemotron, DeepSeek,
Qwen family models), OpenAI-compatible interface hai, aur developer account se free-tier
hosted endpoints milte hain (quota-limited — unlimited kabhi assume na karo). Yeh part
tumhe NVIDIA hosted inference ka **secure, production-grade** integration sikhata hai.

## Is part ke chapters

| Chapter | Kya seekhoge |
|---|---|
| [NVIDIA Setup & First Call](nvidia-setup.md) | Account, API key, env vars, security rules, curl + Python se pehli call, model selection |
| [Chat, Streaming & Tools](nvidia-chat-streaming-tools.md) | Streaming client, structured outputs, tool calling, embedding models, error handling |

## Verified facts (2026-12-18)

| Fact | Value | Source |
|---|---|---|
| Hosted endpoint | `https://integrate.api.nvidia.com/v1` | [docs.api.nvidia.com/nim/reference/llm-apis](https://docs.api.nvidia.com/nim/reference/llm-apis) |
| Compatibility | OpenAI chat/completions shape | same source |
| Auth | `Authorization: Bearer nvapi-...` | same source |
| Catalog | [build.nvidia.com](https://build.nvidia.com/) — per-model reference pages | NVIDIA |
| Streaming | SSE (`stream: true`) | same source |

!!! warning "Model IDs kabhi blindly hardcode mat karo"
    Catalog me models aate-jaate rehte hain. Har project me `NVIDIA_MODEL` env var
    configurable rehta hai, aur pehli baar setup karte waqt tum
    [build.nvidia.com](https://build.nvidia.com/) par jaake current available models +
    unki reference pages (supported parameters) verify karo. Model ID + verification date
    apne project README me record karo — [SOURCE_REGISTER](https://github.com/23f2003236/AI-Engineering/blob/main/SOURCE_REGISTER.md)
    pattern follow karte hue.

## Is part ke baad tumhe kya hona chahiye

1. Apni `nvapi-...` key ko securely configure karna (env vars, `.env` + `.gitignore`).
2. curl aur Python dono se chat call + streaming test karna.
3. 401/403/429/5xx/timeout ka handling + mocked tests chalana.
4. Model selection ka documented process follow karna (catalog → verify → record).

**Shuru karo:** [NVIDIA Setup & First Call →](nvidia-setup.md)
