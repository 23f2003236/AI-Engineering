---
title: LoRA & QLoRA Fine-Tuning
description: How Low-Rank Adaptation reduces trainable weights by 99%, rank/alpha hyperparameters, QLoRA 4-bit NF4, and adapter deployment.
tags: [fine-tuning, mathematics]
status: evergreen
difficulty: intermediate
colab: notebooks/21_lora_qlora_peft.ipynb
---

# 🧬 LoRA & QLoRA — Consumer GPU Par LLM Fine-Tuning

## 1. Problem Pehle
Ek 8B model ka full fine-tuning (weights + gradients + Adam optimizer states) **~120 GB VRAM** mangta hai! **LoRA (Low-Rank Adaptation)** base weights $W_0$ ko freeze karke chhote rank-$r$ matrices $A \in \mathbb{R}^{r \times k}$ aur $B \in \mathbb{R}^{d \times r}$ train karta hai:
$$W = W_0 + \frac{\alpha}{r} (B \cdot A)$$
Result: trainable parameters `< 1%` ho jaate hain! **QLoRA** base $W_0$ ko 4-bit NF4 me load karke 8B fine-tuning ko ek single **16 GB Colab T4 GPU** par possible banata hai.

```mermaid
flowchart LR
    X["Input x"] --> Frozen["Frozen Base W0 (4-bit NF4 in QLoRA)"]
    X --> LoRA["Trainable Low-Rank B * A (rank r=8/16)"]
    Frozen & LoRA --> Add["Sum (+) -> Output"]
```

## 2. Hands-on Code (LoRA Parameter Savings Calculator + PEFT Config Pattern)

```python
def lora_param_ratio(d: int = 4096, k: int = 4096, r: int = 16) -> float:
    full = d * k
    lora = (d * r) + (r * k)
    return round(100.0 * lora / full, 3)

if __name__ == "__main__":
    print(f"LoRA (r=16) trains only {lora_param_ratio()}% of a 4096x4096 projection matrix!")
```

```python
# PEFT + TRL SFTTrainer pattern (Colab GPU: pip install transformers peft trl bitsandbytes)
# from peft import LoraConfig
# peft_config = LoraConfig(r=16, lora_alpha=32, target_modules=["q_proj", "v_proj", "k_proj", "o_proj"], task_type="CAUSAL_LM")
```

## 3. Production Mistakes
- **Forgetting chat template match:** Inference time par training se alag chat template use karne par accuracy crash hoti hai.
- **Overfitting small dataset:** Epoch 1–3 aur validation loss monitor rakho; zyada epochs se catastrophic forgetting hota hai.

## 4. Interview Q&A

**Q1. LoRA inference latency zero kaise rakhta hai?**
*Answer:* Training ke baad $W_{\text{merged}} = W_0 + \frac{\alpha}{r} BA$ pre-compute karke base model me merge kiya ja sakta hai — runtime par zero extra adapter multiplication lagti hai!

**Q2. QLoRA me base model 4-bit hone ke baad bhi compute kis precision me chalta hai?**
*Answer:* Weights 4-bit NF4 me store hote hain, forward/backward me BF16/FP16 me dequantize hote hain, aur LoRA adapters FP16/BF16 me train hote hain. Paged optimizers aur gradient checkpointing add karne par GPU VRAM savings maximum hoti hain, though on-the-fly 4-bit->BF16 dequantization training step time ~20–30% badhati hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LoRA & QLoRA Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Production deployment me trained LoRA adapter ka extra inference latency overhead hatane ka standard tarika kya hai?",
        "options": ["Adapter weights BA ko base W0 me merge kar dena", "Rank r=512 set karna", "Batch size 1 rakhna"],
        "answer": 0,
        "explain": "Linear addition W0 + (alpha/r)*B*A merges cleanly into a single matrix before serving."
      }
    ]
  }
  </script>
</div>

**Related:** [SFT Dataset Prep](dataset-prep-and-sft.md) · [DPO Alignment](dpo-and-alignment.md) · [Quantization & VRAM](../local-llms/quantization-and-vram-math.md)
