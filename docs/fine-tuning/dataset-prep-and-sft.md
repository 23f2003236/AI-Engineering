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

## Flashcard Interview Q&As (Deep Review)

**Q2. SFT dataset curation me '1,000 clean, diverse, verified pairs' '100,000 noisy scraped rows' se better kyun perform karte hain?**
*Answer:* Superficial Alignment Hypothesis (LIMA) aur real tuning dikhati hain ki LLMs knowledge pretraining me seekhte hain; SFT sirf style/format teach karta hai — noisy/contradictory labels model ko hallucinations aur formatting confusion sikha dete hain. `[tags: fine-tuning, data]`

**Q3. Assistant-only loss masking (`label = -100` on user/system prompt tokens) SFT quality kyun improve karta hai?**
*Answer:* Agar user prompt tokens par bhi cross-entropy loss compute ho toh model instructions aur boilerplate copy karne par capacity waste karta hai; sirf assistant completion tokens par loss lagane se target behavior tezi se converge hota hai. `[tags: fine-tuning, sft]`

**Q4. Sequence packing (chhote examples ek context window me pack karna with attention mask boundary) training speed kaise badhata hai?**
*Answer:* Padding short examples to `max_seq_len=4096` 70%+ GPU FLOPs `<pad>` tokens par waste karta hai; block-diagonal attention masks ke saath sample packing near-100% compute utilization deta hai without cross-example leakage. `[tags: fine-tuning, optimization]`

**Q5. SFT training + validation split banate waqt near-duplicate template leakage test metrics ko kaise fake karta hai?**
*Answer:* Agar ek hi user prompt ya synthetic doc ke slightly paraphrased variants train aur eval dono me chale jaayein toh val loss artificially drop dikhta hai — MinHash/embedding deduplication split se pehle mandatory hai. `[tags: fine-tuning, evals]`

**Q6. Evaluation checkpoints aur Catastrophic Forgetting tracking SFT me har epoch par kyun chalate hain?**
*Answer:* Over-training domain JSON examples par model ki general instruction following, safety boundaries, aur math coding skills degrade kar sakti hai — har N steps par general + task benchmarks compare karke early stop karo. `[tags: fine-tuning, evaluation]`

**Q7. Synthetic SFT distillation ('teacher 70B -> student 8B') me rejection sampling aur verification loop kya role play karta hai?**
*Answer:* Teacher model bhi ~10–20% subtle errors karta hai; code compiler, Pydantic schema checks, ya unit tests se sirf verified teacher outputs keep karke student ko clean gold targets milte hain. `[tags: fine-tuning, distillation]`
