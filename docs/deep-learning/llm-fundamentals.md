---
title: LLM Fundamentals
---

# LLM Fundamentals — Pretraining se Inference tak ka Lifecycle

## 1. Introduction

Ab jab transformer ka architecture clear hai, isko **lifecycle** me dekhte hain: model kaise
banaya jaata hai (pretraining → fine-tuning → alignment), production me kaise chalta hai
(inference, decoding, quantisation, serving), aur tumhe engineering decisions me kya
constraints define karta hai (context window, model size, cost). Yeh chapter RAG aur GenAI
parts ka conceptual bridge hai.

## 2. Why does this exist?

Har LLM API call ke peeche ek multi-billion-parameter model hai jo: web-scale data par
trained hua, instruction-following ke liye tuned hua, human feedback se aligned hua, aur
optimized hardware par serve ho raha hai. In stages ko samajh lo to — "kyun mera model
Hindi me weak hai", "kyun hallucinate karta hai", "fine-tune karun ya RAG?" — sab ke
fundamental answers mil jaate hain.

## 3. Learning objectives

- Pretraining (next-token prediction), fine-tuning, instruction tuning, RLHF/alignment
- Inference mechanics: decoding strategies, temperature/top-k/top-p (Part 03 link)
- Context window, tokenisation cost, KV-cache — practical constraints
- Hallucination — kya hai, kyun aata hai, engineering mitigations
- Model size, quantisation, serving basics

## 4. Prerequisites

[Transformers](transformers.md) + [Probability](../mathematics/probability-statistics.md).

## 5. Conceptual explanation

### Stage 1 — Pretraining

Goal: internet-scale text par **next-token prediction** — trillions of tokens par
cross-entropy loss minimise karna ([calculus chapter](../mathematics/calculus-optimization.md)
ka loop, giant scale). Output: **base model** — powerful text completion engine, lekin
"assistant" nahi: prompt ke baad text **continue** karta hai, follow nahi. Cost: months of
GPU-cluster time; capability data quantity + quality + architecture se aati hai (scaling
laws: loss compute ke saath predictably ghat-ta hai).

### Stage 2 — Supervised fine-tuning (SFT) / instruction tuning

Curated (instruction → good response) pairs par fine-tune — model ab "instructions follow"
karna seekhta hai. Yeh "chat model" banata hai. Data quality yahan capability ki ceiling
define karta hai.

### Stage 3 — Alignment (RLHF/DPO)

Human preference data: same prompt ke do responses — "kaunsa better hai?" Preference model
train hota hai, phir policy optimise hota hai (RLHF) ya simpler — **DPO** (direct preference
optimisation). Result: helpful, safe, honest-ish behaviour. Engineering takeaway: alignment
model ko **over-refusal** bhi de sakta hai (safe-but-useless) — prompts design me yeh
consider karo.

### Fine-tuning vs RAG — engineering decision

| | Fine-tuning | RAG |
|---|---|---|
| Kab | Style/format/language adaptation, task behaviour | Knowledge freshness, private docs |
| Update | Retrain (expensive cycle) | Index update (minutes) |
| Cost | High (GPU) | Medium (embedding + infra) |
| Citations | Hard | Natural (sources) |
| Hallucination | Kam nahi hota | Context-grounded (kam) |

Default answer for knowledge problems: **RAG pehle** ([Part 09](../rag/index.md));
fine-tuning jab behaviour (style, format, domain tone) chahiye — dono combine bhi hote hain.

### Inference — decoding mechanics

Generation loop: prompt tokens → logits → sample (greedy/temperature/top-k/top-p) → new
token append → repeat till EOS/max tokens. **KV-cache** har layer ke keys/values store
karta hai ([transformers chapter](transformers.md)) — isliye per-token latency ~constant
rehti hai (context grow par thodi badhti hai).

Sampling knobs ka engineering meaning:

- **Temperature 0–0.3:** factual/Q&A/RAG answers — deterministic-ish.
- **0.7–1.0:** creative generation.
- **Top-p 0.9–0.95:** nucleus sampling — common default.
- Seed (agar provider support kare) + temperature 0 ≈ reproducibility.

### Context window aur economics

Context = input + output tokens ka budget (modern models: 32k–1M+). Constraints:

1. **Memory:** KV-cache context ke saath linear badhta hai — serving cost.
2. **Attention dilution:** bade context me "lost in the middle" — accuracy mid-context par
   girti hai. Isliye RAG me **retrieval quality > dumping everything**.
3. **Cost:** input + output tokens dono bill hote hain — cached/system prompts ke saath
   budget design karo ([production chapter](../production-ai/reliability-observability.md)).

### Hallucination — honest engineering view

Model ek **probability distribution** se text generate karta hai — "truth" ka internal
guarantee nahi hai. High-probability ≠ true. Mitigations (layered):

1. **Grounding:** RAG — answer ko retrieved context se tie karo + citations.
2. **Constrain:** structured outputs (JSON schema) + validation.
3. **Verify:** post-hoc checks (citation chunk match, NLI-style faithfulness scoring).
4. **UX:** uncertainty communicate karo; low-confidence par "pata nahi" allow karo.

Hallucination ko "bug" maan-na galat hai — yeh model behaviour hai jo **system design se
manage** hoti hai.

### Model size aur quantisation

Parameters = capability ka rough proxy (7B → 70B → frontier). Sizes ki units: fp16 ≈ 2
bytes/param → 7B ≈ 14GB. **Quantisation** — weights ko lower precision (int8, int4)
compress: memory ↓ 4×, thoda quality ↓. Serving stack (vLLM/TensorRT-LLM/NIM) batching +
paged KV-cache + optimized kernels — throughput decisions isi layer par hote hain.

## 6. Internal working

Serving pipeline: request → tokenize → prefill (prompt ka parallel forward pass) → decode
loop (token-by-token, KV-cache) → detokenize → SSE stream. Batching: multiple requests ek
sath process (continuous batching throughput ka key). Prefill compute-bound, decode
memory-bandwidth-bound — latency/throughput tradeoffs inhi two phases se aate hain.

## 7. Visual explanation

```mermaid
flowchart LR
    subgraph Training["(Provider ke paas hota hai)"]
        PT["Pretraining<br/>next-token, trillions tokens"] --> SFT["SFT / instruction tuning<br/>(curated pairs)"]
        SFT --> AL["Alignment<br/>RLHF / DPO"]
    end
    AL --> DEPLOY["Deployed model<br/>(NIM endpoints etc.)"]
    subgraph Serving["(Tumhare system ka interaction)"]
        DEPLOY --> INF["Inference API<br/>prefill + decode + KV-cache"]
        INF --> DEC["Decoding knobs<br/>T, top-k, top-p, stop"]
    end
    DEC --> APP["Your app:<br/>RAG / agents / validation"]
```

**Diagram kya batata hai:** tumhari engineering boundary — training provider ke control
me hai; tum serving interaction + app-layer design se value banate ho. Yeh mental model
hi "AI Engineer vs researcher" ka divide hai.

## 8. Code demonstration — decoding strategies ka effect

```python
# decoding_demo.py — greedy vs temperature vs top-p sampling ka feel
import math, random

def softmax(logits, temperature=1.0):
    scaled = [z / temperature for z in logits]
    m = max(scaled); exps = [math.exp(s - m) for s in scaled]
    t = sum(exps); return [e / t for e in exps]

def sample(probs, top_p=None):
    order = sorted(range(len(probs)), key=lambda i: -probs[i])
    if top_p is not None:
        keep, cum = [], 0.0
        for i in order:
            keep.append(i); cum += probs[i]
            if cum >= top_p: break
        total = sum(probs[i] for i in keep)
        probs = [probs[i] / total if i in keep else 0.0 for i in range(len(probs))]
    r, c = random.random(), 0.0
    for i, p in enumerate(probs):
        c += p
        if r <= c: return i
    return len(probs) - 1

if __name__ == "__main__":
    logits = [2.5, 1.8, 1.2, 0.3, -0.5]   # 5 candidate tokens
    random.seed(1)
    for name, kwargs in [("greedy (T→0)", dict(temperature=0.05)),
                         ("T=1.0", dict(temperature=1.0)),
                         ("T=1.0, top_p=0.6", dict(temperature=1.0, top_p=0.6))]:
        probs = softmax(logits, kwargs["temperature"])
        picks = [sample(probs, top_p=kwargs.get("top_p")) for _ in range(10)]
        print(f"{name:20s} → token indices: {picks}")
```

## 9. Line-by-line explanation

- `temperature=0.05` — near-greedy: distribution sharp → har sample same top token.
- `top_p` filter — cumulative probability threshold ke aage ke tokens drop; renormalise
  (nucleus sampling).
- 10 samples — diversity ka feel: greedy me all same, T=1 me spread, top_p me restricted
  spread.

## 10. Execution aur 11. Expected output

```text
greedy (T→0)         → token indices: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
T=1.0                → token indices: [0, 1, 0, 0, 2, 1, 0, 3, 0, 1]
T=1.0, top_p=0.6     → token indices: [0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
```

T=1 me rare tokens (index 3) bhi aa gaye; top_p=0.6 ne unhe cut kar diya — diversity
control ka direct demo.

## 12. Practical application

- **RAG answering:** T≈0–0.2 + citations + faithfulness checks.
- **Structured extraction:** JSON schema + low T + validation retries.
- **Creative tasks:** T 0.7–0.9 + top_p 0.9.
- **Cost control:** context trimming, prompt caching (agar provider support), smaller
  model routing for easy queries.

## 13. Common mistakes

- **RAG me high temperature** — grounded answers me randomness = contradictions.
- **"Model ne galat bola" = bug report** — evaluation-driven iteration chahiye, vibecoding nahi.
- **Context me sab kuch dump karna** — dilution + cost; rerank + trim karo.
- **Fine-tuning ko knowledge-update samajhna** — SFT se facts ka reliable injection nahi
  hota; RAG use karo.
- **Quantisation blindly** — quality-sensitive tasks pe eval-first migrate karo.

## 14. Performance aur security

- **Performance:** prefill/decode split, continuous batching, quantised serving, streaming
  UX (perceived latency ↓).
- **Security:** model endpoints ko internal service banao (keys never client-side);
  output filtering (PII, injection payloads) app layer me; supply-chain: model weights
  trusted source se ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. `decoding_demo.py` me apne logits dalo aur 3 strategies compare karo.
2. Context budget exercise: system prompt + 5 retrieved chunks + history ka token estimate
   likho (est. 4 chars/token), cost per call calculate karo (assume $0.15/1M input).
3. Hallucination experiment: kisi LLM ko apne private doc ke baare me (bina context)
   sawal poocho — observation note karo.
4. RAG vs fine-tuning decision: 3 scenarios likho aur justify karo.

**Answers:** 2 — e.g., 3k tokens ≈ $0.00045/call; 10k calls/day ≈ $4.5/day — scale se cost
visible. 3 — confident-sounding but fabricated details (typical). 4 — style adaptation →
fine-tune; private knowledge → RAG; both → hybrid.

## 16. Interview Questions

**Q1. Pretraining, SFT, RLHF — teeno ka role?**
*Answer:* Pretraining = language/world knowledge via next-token (base model). SFT =
instruction-following format. RLHF/DPO = human preferences se behaviour align. Result:
knowledge pretraining se, behaviour baaki dono se.

**Q2. Temperature ka internal mechanism?**
*Answer:* Softmax se pehle logits ÷ T. Low T → sharp distribution (greedy-like); high T →
flat (diverse). Top-p/top-k sampling set restrict karte hain. Structured JSON extraction ya SQL generation me hamesha low temperature (`0.0–0.2`) rakho taaki syntax tokens deterministic rahein aur creative drift na ho.

**Q3. Hallucination kyun hota hai aur engineering-level mitigations?**
*Answer:* Model distribution se sample karta hai, truth-verification built-in nahi.
Mitigate: RAG grounding + citations, structured outputs + validation, faithfulness eval,
uncertainty UX, low-T for factual paths.

**Q4. Context window ke practical constraints?**
*Answer:* Cost (tokens billed), latency (prefill), memory (KV-cache), attention dilution
(lost-in-middle). Isliye: retrieval quality, trimming, caching, reranking — engineering
responses. Isliye naive 'stuff everything in 128k context' pattern high TTFT latency aur noisy hallucinations laata hai jab tak smart retrieval + pruning na ho.

**Q5. KV-cache kya optimize karta hai?**
*Answer:* Decode phase me har naya token ke liye purane tokens ka recompute nahi — O(n²)
→ O(n) per token. Memory tradeoff: cache size context×layers×heads×dim×dtype. Serving engines me PagedAttention aur Grouped-Query Attention (GQA) KV-cache blocks efficiently share aur shrink karke zyada concurrent requests fit karte hain.

## 17. Quick Revision

- Lifecycle: pretrain → SFT → align → serve; tum serving + app layer own karte ho.
- Decoding knobs = distribution control; factual paths low-T.
- Context = budget + dilution + memory; retrieval quality > context dumping.
- Hallucination = managed system design problem (grounding + validation + eval).
- Quantisation/serving stacks = scale economics.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — LLM Fundamentals">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "RAG aur structured outputs me deterministic behavior ke liye temperature typically kya rakhte hain?",
        "options": ["0.0 – 0.2", "1.5 – 2.0", "5.0"],
        "answer": 0,
        "explain": "Low temperature sharpens logits toward the highest-probability grounded tokens."
      }
    ]
  }
  </script>
</div>

- [Generative AI Engineering](../generative-ai/index.md) — APIs me ye concepts
- [NVIDIA NIM](../nvidia-nim/index.md) — hosted inference hands-on
- [RAG Introduction](../rag/rag-introduction.md) — knowledge grounding deep-dive

## 19. References

- Attention Is All You Need — [arxiv.org/abs/1706.03762](https://arxiv.org/abs/1706.03762) (verified 2026-12-18)
- InstructGPT (RLHF) — [arxiv.org/abs/2203.02155](https://arxiv.org/abs/2203.02155) (verified 2026-12-18)
- DPO — [arxiv.org/abs/2305.18290](https://arxiv.org/abs/2305.18290) (verified 2026-12-18)
- Scaling laws (Kaplan et al.) — [arxiv.org/abs/2001.08361](https://arxiv.org/abs/2001.08361) (verified 2026-12-18)
