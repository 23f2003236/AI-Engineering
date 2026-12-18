---
title: Multimodal AI, Audio, Routing & Caching
---

# Multimodal AI, Audio, Model Routing, Fallback & Batching

## 1. Introduction

Production Generative AI apps sirf text chat tak seemit nahi hote. Real systems me **images aur PDFs (Vision-Language Models)**, **voice (Speech-to-Text / Text-to-Speech)**, **cost-aware model routing**, **provider fallback**, **caching**, aur **batching** ek saath kaam karte hain. Yeh chapter Part 06 ke advanced GenAI building blocks ko first principles se cover karta hai.

## 2. Why does this exist?

- **Documents visually rich hote hain:** invoices, charts, tables, screenshots — pure text extraction layout tod deta hai; Vision-Language Models (VLMs) seedhe image/page dekh kar structure samajhte hain.
- **Voice interfaces:** customer support calls, accessibility, voice assistants me STT → LLM → TTS pipeline chalti hai.
- **Economics & reliability:** har query ko sabse mehenge frontier model par bhejna paisa barbad karta hai, aur ek provider down hone par app band nahi honi chahiye.

## 3. Learning objectives

- Vision-Language Models (VLMs) me image input (`image_url` / base64) aur document understanding
- Audio pipeline: STT (Whisper-style) + LLM + TTS streaming tradeoffs
- Model routing (complexity/cost/capability) aur fallback chains
- Exact vs semantic caching aur batching (latency vs throughput)

## 4. Prerequisites

[LLM API Fundamentals](llm-api-fundamentals.md) + [Prompt Engineering](prompt-engineering.md).

## 5. Conceptual explanation

### Vision-Language Models (VLMs) aur Document Understanding

OpenAI-compatible APIs me user message ka `content` string ke bajaye **content parts array** ban jaata hai:

```python
messages = [
    {
        "role": "user",
        "content": [
            {"type": "text", "text": "Is invoice image se total amount aur date JSON me nikalo."},
            {"type": "image_url", "image_url": {"url": "data:image/png;base64,<BASE64_DATA>"}},
        ],
    }
]
```

- **Image tokenization:** VLM image ko patches me split karke visual tokens banata hai (high resolution = zyada input tokens = higher latency/cost).
- **Document understanding:** scanned PDFs ke liye 2 patterns: (1) OCR/layout parser → text → LLM, ya (2) page image → VLM direct extraction. Charts/tables me VLM accuracy zyada hoti hai.

### Audio fundamentals (STT & TTS)

- **Speech-to-Text (STT):** audio stream → chunking/VAD (Voice Activity Detection) → transcript (e.g. Whisper/Conformer).
- **Text-to-Speech (TTS):** LLM se sentence-by-sentence stream lekar audio synthesize karna taaki Time-to-First-Audio (TTFA) < 500 ms rahe.

### Model Routing, Fallback, Caching & Batching

| Technique | Goal | How it works | Tradeoff |
|---|---|---|---|
| **Model Routing** | Cost & latency kam karna | Easy classification/extraction small model par; hard reasoning large model par | Classifier overhead (~3–5 ms) + misrouting risk |
| **Model Fallback** | High availability | Primary 429/5xx/timeout par secondary model/provider par failover | Slightly different output style/schema accuracy |
| **Prompt/Response Caching** | Repeat cost & TTFT kam karna | Provider prefix caching (static system prompt) + app-level Redis exact/semantic cache | Stale/wrong hit risk (semantic cache me strict threshold >= 0.96 rakho) |
| **Batching** | Offline throughput max | Embeddings/evals ko 32–128 items ke batches me bhejna ya async Batch API | Higher per-item wait (real-time chat ke liye nahi) |

## 6. Internal working

Ek production gateway request flow:
1. Request normalize karo (text + optional image/audio metadata).
2. Exact/semantic cache check (hit → zero LLM cost).
3. Router rules + complexity score se target model pick karo (`small` vs `large`, ya `vlm` agar image present ho).
4. Primary call with timeout; 429/5xx par bounded retry, phir fallback model par route.

## 7. Visual explanation

```mermaid
flowchart LR
    In["Input\n(Text | Image | Audio->STT)"] --> Cache{"Cache Hit?"}
    Cache -->|"yes"| Out["Cached Response"]
    Cache -->|"no"| Route{"Router\n(has_image? complexity?)"}
    Route -->|"image"| VLM["Vision-Language Model"]
    Route -->|"simple"| Small["Fast / Small LLM"]
    Route -->|"complex"| Large["Reasoning LLM"]
    Small -->|"429 / 5xx"| Fallback["Fallback Provider"]
    VLM & Large & Fallback --> Out
```

**Diagram kya batata hai:** input type aur complexity dekh kar router sahi model class chunta hai, jabki cache repeat work aur fallback chain provider outages absorb karti hai.

## 8. Code demonstration — Multimodal payload + Router + Fallback (runnable mock)

```python
# routing_fallback_demo.py
from dataclasses import dataclass

@dataclass
class RouteDecision:
    tier: str
    model: str

def route_request(prompt: str, *, has_image: bool = False) -> RouteDecision:
    if has_image:
        return RouteDecision(tier="vision", model="vision-model-placeholder")
    complex_signals = ("architect", "tradeoff", "proof", "debug", "compare")
    if len(prompt) > 250 or any(w in prompt.lower() for w in complex_signals):
        return RouteDecision(tier="reasoning", model="large-model-placeholder")
    return RouteDecision(tier="fast", model="small-model-placeholder")

def call_with_fallback(prompt: str, *, primary_fails: bool = False) -> dict:
    decision = route_request(prompt)
    try:
        if primary_fails:
            raise TimeoutError("Primary upstream timed out")
        return {"model": decision.model, "fallback_used": False, "reply": f"[{decision.tier}] OK"}
    except TimeoutError:
        return {"model": "fallback-model-placeholder", "fallback_used": True, "reply": "[fallback] OK"}

if __name__ == "__main__":
    print(route_request("Classify: refund please"))
    print(route_request("Compare RAG vs fine-tuning tradeoffs in detail"))
    print(route_request("Extract table", has_image=True))
    print(call_with_fallback("Hello", primary_fails=True))
```

## 9. Execution (Windows & Linux)

=== "Windows PowerShell"

    ```powershell
    python routing_fallback_demo.py
    ```

=== "Linux / Bash"

    ```bash
    python3 routing_fallback_demo.py
    ```

## 10. Common mistakes & Security

- **Unsanitized image URLs (SSRF):** Agar user `image_url` me `http://169.254.169.254/...` de aur server fetch kare to SSRF vulnerability! Always validate URL allowlists ya client-uploaded bytes ko base64/object-store ke through pass karo.
- **Unbounded image size:** 20 MB raw image bhejne se request fail/OOM hoti hai — resize + MIME/size cap enforce karo.
- **Semantic cache leakage:** Multi-tenant app me cache key me `tenant_id` mandatory rakho.

## 11. Exercises & Interview Questions

1. **Exercise:** `route_request` me token-budget override add karo (`max_cost_tier="low"` hamesha `fast` model return kare).
2. **Interview Q: Prefix caching vs Response caching me kya farq hai?**
   *Answer:* Prefix caching LLM provider ke KV-cache me repeated system prompt/few-shot prefix reuse karta hai (har unique user question par bhi fast TTFT); Response caching app-side poora answer cache karta hai exact/near-identical queries ke liye.
3. **Interview Q: Scanned multi-column PDF ke liye pure text extraction kyun fail hota hai?**
   *Answer:* Reading order mix ho jaata hai aur charts/tables lost hote hain; layout-aware parser + VLM visual understanding required hoti hai. Chhote diagrams/tables ko clean Markdown/captions me convert karke index karna retrieval precision aur faithfulness dono dramatically boost karta hai.

<div class="atlas-quiz" data-title="Quick Knowledge Check — Multimodal & Routing">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "User ke diye image URL ko server se fetch karte waqt sabse bada security risk kya hai?",
        "options": ["SSRF (Server-Side Request Forgery) aur oversized image OOM", "Cosine distance negative hona", "UTF-8 bom error"],
        "answer": 0,
        "explain": "Untrusted URLs internal metadata endpoints hit kar sakte hain — size caps, MIME check, aur SSRF allowlist zaroori hai."
      },
      {
        "q": "Model routing ka primary engineering objective kya hai?",
        "options": ["Easy queries cheap/fast model par bhejna aur complex queries reasoning model par", "Har query sabse bade model par bhejna", "Randomly provider pick karna"],
        "answer": 0,
        "explain": "Routing latency aur token cost dono significantly kam karti hai bina accuracy drop kiye."
      }
    ]
  }
  </script>
</div>

## 12. Quick Revision & References

- Multimodal = `content` array with `text` + `image_url`; audio = VAD + STT → LLM → streaming TTS.
- Routing + Fallback + Caching + Batching = production GenAI economics & resilience pillars.
- **References** (verified 2026-12-18): [OpenAI Vision / Chat API](https://platform.openai.com/docs/api-reference/chat), [NVIDIA API Catalog](https://build.nvidia.com/).
