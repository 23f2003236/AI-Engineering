---
title: Part 20 — Open-Source LLMs & Local Inference
description: Hugging Face ecosystem, Ollama, llama.cpp, vLLM, quantization formats (GGUF/AWQ), and GPU VRAM math.
tags: [local-llm, deep-learning]
---

# 🦙 Part 20 — Open-Source LLMs & Local Inference

## Why This Part Matters
Hosted APIs (`integrate.api.nvidia.com/v1`, OpenAI, Anthropic) fast prototyping ke liye zabardast hain, lekin real enterprise AI engineering me kai baar strict requirements aati hain: **zero external data egress (healthcare/banking privacy)**, **zero per-token API bill at high volume**, ya **offline laptop/edge deployment**. Is Part ko master karne ke baad tum Hugging Face licenses audit kar paoge, exact GPU VRAM budget calculate kar paoge, aur **Ollama / llama.cpp / vLLM** ke beech architectural tradeoffs confidently choose karoge.

## Prerequisites & Time Estimate
- **Prerequisites:** [Part 05 — Inference Optimization & LLM Fundamentals](../deep-learning/inference-optimization.md), [Part 06 — GenAI APIs](../generative-ai/llm-api-fundamentals.md), aur basic terminal comfort.
- **Estimated Study Time:** 6–8 hours (theory + local Ollama pull + Python VRAM math verification + quiz).

## Complete Chapter Map

| Chapter | Kya Seekhoge | Core Skill |
|---|---|---|
| [Hugging Face Ecosystem & Licenses](huggingface-ecosystem.md) | Model cards, Apache 2.0 vs Llama Community licenses, safetensors security, chat templates | Picking safe open-weights models |
| [Ollama, llama.cpp & vLLM Runtimes](ollama-vllm-llamacpp.md) | Consumer GGUF inference vs production PagedAttention continuous batching (`vLLM`) | Laptop dev vs multi-user GPU serving |
| [Quantization (GGUF/AWQ) & VRAM Math](quantization-and-vram-math.md) | FP16/INT8/4-bit formats, KV-cache OOM formula, interactive JS + runnable Python calculator | Sizing GPUs accurately (`RTX 4060` vs `A100`) |

## Project This Part Feeds
- [Project 02 — NVIDIA Gateway](../projects/02-nvidia-gateway.md) & [Part 07 — Provider-Agnostic Adapters](../nvidia-nim/provider-agnostic-and-local-models.md): OpenAI-compatible `base_url` swap karke ek hi FastAPI service ko NVIDIA NIM ya local Ollama/vLLM par chalana.

## Common Mistakes Beginners Make
1. **Model weights se hi VRAM maanna:** 8B 4-bit model sirf `~4.5 GB` weights leta hai, par 32k context + 16 concurrent users par **KV-cache VRAM** easily weights se double hokar CUDA OOM crash kara deta hai.
2. **Weights license check skip karna:** Har "open-weights" model Apache 2.0 nahi hota — commercial usage caps ya attribution clauses check karna production deploy se pehle mandatory hai.
3. **Production traffic par Ollama single-thread benchmark kar lena:** High concurrency (50+ QPS) par continuous batching aur PagedAttention chahiye — jahan `vLLM` / TensorRT-LLM shines karte hain.

## 5-Question Self-Check
1. `safetenors` format purane `.bin` / PyTorch pickle checkpoints se security ke maamle me safe kyun maana jaata hai?
2. Grouped-Query Attention (GQA) `num_kv_heads` kam rakh kar 32k context ke KV-cache VRAM par kya asar daalta hai?
3. `GGUF Q4_K_M` aur `AWQ 4-bit` me hardware deployment target ka difference kya hai?
4. Ek `Qwen/Llama 8B` FP16 model aur 4-bit quantized variant ke weights approx kitna VRAM lete hain?
5. Continuous batching + PagedAttention `vLLM` ki throughput utilization kaise badhate hain?

**Shuru karo:** [Hugging Face Ecosystem →](huggingface-ecosystem.md)
