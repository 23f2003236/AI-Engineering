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
