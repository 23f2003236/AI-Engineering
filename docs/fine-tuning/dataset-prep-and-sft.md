---
title: Dataset Prep & Supervised Fine-Tuning (SFT)
description: RAG vs Fine-Tuning decision tree, chat-template formatting, deduplication, contamination checks, and SFT loss masking.
tags: [fine-tuning, llm]
status: evergreen
difficulty: intermediate
---

# 📋 Dataset Prep & Supervised Fine-Tuning (SFT)

## 1. Decision Tree: Prompting vs RAG vs Fine-Tuning
- **Need new/private facts?** → **RAG** (instant updates, citations).
- **Need consistent tone, domain style, strict compact JSON schema, or distilling a 70B model into an 8B model?** → **SFT / Fine-Tuning**.
- **Important rule:** Fine-tuning se naye mutable facts reliably inject nahi hote — model style seekhta hai, database nahi!

## 2. SFT Data Quality > Volume
- 1,000 clean, deduplicated, human-verified `(messages)` examples 50,000 noisy scraped examples ko har benchmark par beat karte hain.
- **Loss Masking (`assistant` tokens only):** Training loop me system/user prompt tokens par loss `-100` mask karte hain taaki model sirf assistant responses generate karna seekhe!

```mermaid
flowchart LR
    Raw["Raw Logs / Synthetic Data"] --> Clean["Dedupe + PII Scrub + Schema Validate"]
    Clean --> Split["Train / Val Split (No Leakage)"]
    Split --> Tpl["Apply Model Chat Template"]
    Tpl --> Train["SFT Training (Assistant Loss Only)"]
```

## 3. Hands-on Code (JSONL SFT Dataset Validator)

```python
import json

def validate_sft_record(line: str) -> bool:
    row = json.loads(line)
    msgs = row.get("messages", [])
    roles = [m.get("role") for m in msgs]
    return "user" in roles and roles[-1] == "assistant" and all(m.get("content", "").strip() for m in msgs)

if __name__ == "__main__":
    sample = '{"messages":[{"role":"user","content":"Summarize SLA"},{"role":"assistant","content":"P1 SLA is 4h."}]}'
    print("Valid SFT row?", validate_sft_record(sample))
```

## 4. Interview Q&A

**Q1. Company ki daily updating PDF policies yaad rakhwane ke liye fine-tuning galat choice kyun hai?**
*Answer:* Fine-tuning costly/slow hai har policy edit par retrain karna padta hai, citations nahi deta, aur rare facts hallucinate ho sakte hain — RAG instant updates + provenance deta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="SFT Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "SFT training me user/system prompt tokens par loss mask kyun karte hain?",
        "options": ["Taaki model sirf assistant reply tokens predict karna seekhe", "Tokens delete karne ke liye", "VRAM double karne ke liye"],
        "answer": 0,
        "explain": "Masking prompt tokens prevents wasting capacity memorizing user queries."
      }
    ]
  }
  </script>
</div>

**Related:** [LoRA & QLoRA](lora-qlora-peft.md) · [RAG Introduction](../rag/rag-introduction.md)
