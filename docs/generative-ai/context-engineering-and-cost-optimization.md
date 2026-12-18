---
title: Context Engineering & Cost Optimization
description: Managing context budgets, lost-in-the-middle mitigation, prefix caching, history compaction, and token cost math.
tags: [genai, production, rag]
status: evergreen
difficulty: intermediate
---

# 💰 Context Engineering & Token Cost Optimization

## 1. Problem Pehle
128k context window milne ka matlab yeh nahi ki tum har request me 50k tokens bhej do! Big context = slow TTFT, high bill, aur **"Lost in the Middle"** (LLMs context ke beech ki information miss kar dete hain!). **Context Engineering** right information ko right position par minimum tokens me fit karne ki art hai.

## 2. Core Levers
1. **History Compaction:** Long chat threads me har turn par poori 50-turn history bhejne ke bajaye last `6` turns + rolling summary rakho.
2. **Prefix Caching Friendly Prompts:** Static system instructions + tools hamesha prompt ke **start** me rakho aur dynamic user timestamps/docs **end** me — isse provider KV-prefix cache hit hota hai!
3. **Top-k + Rerank Trimming:** 20 noisy chunks ke bajaye reranked top-4 high-signal chunks bhejo.

```mermaid
flowchart LR
    H["50 Chat Turns"] --> Comp["Keep Last 6 + Summary"]
    Docs["20 Retrieved Chunks"] --> Rerank["Rerank -> Top 4"]
    Sys["Static System Prompt (Prefix Cached)"] --> Payload["Lean Final Context"]
    Comp & Rerank --> Payload
```

## 3. Hands-on Code (History + Context Budget Trimmer)

```python
def trim_history(messages: list[dict], max_chars: int = 400) -> list[dict]:
    system = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]
    kept, used = [], 0
    for msg in reversed(rest):
        if used + len(msg["content"]) > max_chars:
            break
        kept.append(msg)
        used += len(msg["content"])
    return system + list(reversed(kept))

if __name__ == "__main__":
    msgs = [
        {"role": "system", "content": "Be concise."},
        {"role": "user", "content": "Old message " * 30},
        {"role": "user", "content": "Latest question about RRF?"},
    ]
    print([m["role"] for m in trim_history(msgs, max_chars=80)])
```

## 4. Interview Q&A

**Q1. "Lost in the Middle" phenomenon kya hai aur RAG me kaise mitigate karte ho?**
*Answer:* LLMs prompt ke start aur end ki info better attend karte hain vs middle; mitigation = smaller top-k after reranking aur sabse relevant chunks ko edges par rakhna.

**Q2. Provider prefix caching break hone ka sabse common bug kya hai?**
*Answer:* System prompt ke start me dynamic `current_timestamp` ya per-request UUID daal dena — static prefix start me rakhne par cache hit hota hai. Dynamic date, user ID, aur retrieved RAG context ko hamesha prompt ke bilkul end me rakho taaki lamba static system instruction + tool definitions block cache hits paayein.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Context Engineering Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "System prompt me timestamp sabse upar rakhne se kya problem hoti hai?",
        "options": ["Har request par KV prefix cache invalidate ho jaata hai", "JSON parse fail hota hai", "UTF-8 break hota hai"],
        "answer": 0,
        "explain": "Changing prefix bytes prevents KV-cache reuse across requests."
      }
    ]
  }
  </script>
</div>

**Related:** [Multimodal & Routing](multimodal-and-routing.md) · [Cost & Latency Optimization](../production-ai/cost-latency-optimization.md) · [Ingestion & Chunking](../rag/ingestion-chunking.md)
