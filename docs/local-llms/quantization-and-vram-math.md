---
title: Quantization (GGUF / AWQ / GPTQ) & VRAM Math
description: Understanding weight precision (FP16, INT8, INT4), quantization formats, and calculating exact GPU VRAM requirements.
tags: [local-llm, mathematics]
status: evergreen
difficulty: intermediate
---

# 🧮 Quantization (GGUF / AWQ / GPTQ) & VRAM Calculator

## 1. Problem Pehle
Ek 8B parameter model `FP16` (2 bytes/param) me **16 GB** sirf weights ke liye leta hai — jo standard 8 GB ya 12 GB consumer GPU me fit nahi hota! **Quantization** weights ko 16-bit floats se 8-bit ya 4-bit integers me map karke ~4× VRAM bachata hai with minimal quality drop.

## 2. Formats & Interactive Calculator
- **GGUF (`Q4_K_M`, `Q5_K_M`, `Q8_0`):** `llama.cpp` / Ollama standard; CPU + GPU hybrid layers support karta hai.
- **AWQ (Activation-aware Weight Quantization) & GPTQ:** GPU-first 4-bit formats used in vLLM (protecting salient 1% weight channels).
- **Rule of Thumb:** `VRAM_GB ≈ Params_B × Bytes_Per_Param × 1.2` (20% KV-cache + CUDA activations headroom!).

<div id="atlas-vram-calc" class="atlas-card-box"></div>

## 3. Interview Q&A

**Q1. `Q4_K_M` vs `FP16` me kya tradeoff hota hai?**
*Answer:* `Q4_K_M` (~0.5–0.6 B/param) VRAM footprint ~3× kam aur memory-bandwidth decode fast karta hai, with slight perplexity increase (coding/exact reasoning me `Q6_K`/`Q8_0` ya `FP16` better rehta hai).

## 4. Interactive Quiz

<div class="atlas-quiz" data-title="Quantization Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "4-bit quantization (`0.5 B/param`) me 14B model ke sirf weights approx kitna VRAM lenge?",
        "options": ["~7 GB (+ KV-cache overhead)", "~28 GB", "~56 GB"],
        "answer": 0,
        "explain": "14B × 0.5 bytes = 7 GB base weight storage."
      }
    ]
  }
  </script>
</div>

**Related:** [Inference Optimization](../deep-learning/inference-optimization.md) · [Ollama & vLLM](ollama-vllm-llamacpp.md)

## Flashcard Interview Q&As (Deep Review)

**Q2. Inference VRAM sizing me model weights ke alawa KV Cache aur activation memory formula kyun calculate karna padta hai?**
*Answer:* Sirf `params * bytes_per_weight` nikalna trap hai — 32k context aur 16 concurrent requests par KV cache (`2 * layers * kv_heads * head_dim * seq_len * batch * dtype`) weights se zyada VRAM khakar OOM crash kara sakta hai. `[tags: local-llms, vram]`

**Q3. Weight quantization (`AWQ`/`GPTQ` INT4) vs KV-Cache quantization (`FP8` KV) me alag bottlenecks kya hain?**
*Answer:* 4-bit weight quantization static GPU footprint aur memory-bandwidth decode latency cut karta hai, jabki FP8 KV-cache quantization long-context concurrency double karne deta hai bina quality collapse kiye. `[tags: local-llms, quantization]`

**Q4. `GGUF Q4_K_M` vs `AWQ`/`FP8` format pick karte waqt hardware target kaise decide karta hai?**
*Answer:* `GGUF` (`llama.cpp` / Ollama) mixed CPU+GPU offloading aur Apple Unified Memory par unmatched flexibility deta hai, jabki `AWQ`/`GPTQ`/`FP8` pure NVIDIA GPU clusters par vLLM Tensor Cores aur Marlin kernels se high throughput dete hain. `[tags: local-llms, formats]`

**Q5. Grouped-Query Attention (GQA) `num_kv_heads` chhota rakh kar local deployment VRAM math kaise badalta hai?**
*Answer:* Llama-3 8B me 32 query heads ke bajay sirf 8 KV heads hone se KV-cache memory 4x shrink hoti hai, jisse consumer 8–16 GB GPUs par bhi long context comfortably run ho jaata hai. `[tags: local-llms, architecture]`

**Q6. Activation-aware Weight Quantization (AWQ) naive Round-to-Nearest (RTN) 4-bit se better accuracy kyun rakh pata hai?**
*Answer:* AWQ observe karta hai ki ~0.1–1% salient weights large activation magnitudes par heavily impact daalte hain, isliye un critical channels ko scale protect karke quantization error minimize karta hai. `[tags: local-llms, quantization]`

**Q7. Context window limit `max_model_len` vLLM startup par unnecessarily `128k` set karne se startup OOM ya low concurrency kyun aati hai?**
*Answer:* Serving engine pre-allocated KV blocks aur worst-case activation buffers `max_model_len` ke hisaab se reserve karta hai; actual workload ke mutabik `8k–16k` rakhne se simultaneous user concurrency dramatically badhti hai. `[tags: local-llms, vllm]`

**Q8. Dual consumer GPUs (`2x RTX 3090 24GB`) par Tensor Parallelism vs Pipeline Parallelism latency aur PCIe trade-off?**
*Answer:* Tensor Parallelism (TP=2) har layer ko split karke low single-stream latency deta hai par har token par NVLink/PCIe AllReduce sync maangta hai; Pipeline Parallelism kam communication karta hai par pipeline bubbles aur higher latency laata hai. `[tags: local-llms, gpu]`
