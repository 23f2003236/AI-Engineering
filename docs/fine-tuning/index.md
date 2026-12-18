---
title: Part 21 — Fine-Tuning & Alignment
description: RAG vs Fine-Tuning decision framework, SFT dataset preparation, LoRA/QLoRA adapters, and DPO alignment basics.
tags: [fine-tuning, deep-learning]
---

# 🎛️ Part 21 — Fine-Tuning, LoRA & Alignment

## Why This Part Matters
Beginners aksar sochte hain *"company documents yaad karane ke liye model fine-tune kar dete hain"* — jo aksar sabse mehenga aur galat choice hota hai! Lekin jab tumhe **consistent niche JSON/SQL style, domain reasoning patterns, strict latency distillation (70B → 8B), ya behavior alignment** chahiye, tab SFT, LoRA, QLoRA, aur DPO pure prompting aur RAG se kahin better results dete hain. Is Part me hum full theory + Colab T4 runnable LoRA workflow build karte hain.

## Prerequisites & Time Estimate
- **Prerequisites:** [Part 05 — Neural Networks & LLM Fundamentals](../deep-learning/llm-fundamentals.md), [Part 09 — RAG Introduction](../rag/rag-introduction.md).
- **Estimated Study Time:** 7–10 hours (decision tradeoffs + dataset cleaning + LoRA notebook).

## Complete Chapter Map

| Chapter | Kya Seekhoge | Core Outcome |
|---|---|---|
| [Dataset Prep & Supervised Fine-Tuning (SFT)](dataset-prep-and-sft.md) | Prompting vs RAG vs SFT decision matrix, ChatML formatting, deduplication, assistant-only loss masking | High-signal training datasets without overfitting |
| [LoRA & QLoRA with PEFT](lora-qlora-peft.md) | Low-rank `W + BA` math, rank `r`/`alpha` tuning, 4-bit NF4 + double quant (`QLoRA`), Colab notebook | Fine-tuning 8B models on free 16 GB T4 GPU |
| [DPO, RLHF & Alignment Basics](dpo-and-alignment.md) | Why SFT isn't enough for tone/safety, preference pairs (`chosen` vs `rejected`), DPO loss intuition | Practical alignment without PPO instability |

## Related Labs & Chapters
- Interactive Colab Lab: [`notebooks/21_lora_qlora_peft.ipynb`](https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/21_lora_qlora_peft.ipynb)
- Connects with: [Quantization & VRAM Math](../local-llms/quantization-and-vram-math.md) · [Evals CI Gates](../evals/llm-as-judge-and-ci-gates.md).

## Common Mistakes Beginners Make
1. **Dynamic knowledge ke liye fine-tuning karna:** Prices, policies, aur daily docs RAG me jaate hain; model weights badalne ke baad bhi hallucinations zero nahi hote!
2. **Garbage dataset volume par focus karna:** 50,000 noisy synthetic rows se 1,000 human-verified diverse examples **hamesha** better model banate hain (LIMA / SFT insight).
3. **Train aur Eval contamination:** Validation prompts ya near-duplicates training split me leak ho jaane se fake high accuracy dikhti hai.

## 5-Question Self-Check
1. Kab tum Prompting → RAG → LoRA Fine-Tuning choose karoge? Ek concrete example do har case ka.
2. LoRA me `r=16, lora_alpha=32` ka actual matrix shapes aur scaling par kya effect padta hai?
3. QLoRA me base weights `NF4` me hote hue bhi gradients aur adapter updates kis precision (`BF16`/`FP16`) me compute hote hain?
4. SFT loss masking (sirf assistant response tokens par cross-entropy compute karna) kyun zaroori hai?
5. DPO classic RLHF (Reward Model + PPO) ke muqable engineers ke liye zyada simple aur stable kyun hai?

**Shuru karo:** [Dataset Prep & SFT →](dataset-prep-and-sft.md)
