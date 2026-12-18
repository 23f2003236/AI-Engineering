---
title: Transformers
---

# Transformers — Self-Attention se GPT tak

## 1. Introduction

2017 ka ek paper — *"Attention Is All You Need"* — ne NLP ki duniya badal di. Aaj ka har
LLM (GPT, Llama, Mistral, DeepSeek, Nemotron) isi **Transformer architecture** par khada
hai. Is chapter me attention ka mechanics — Q/K/V, multi-head, positional encoding,
residuals — ko step-by-step, diagrams aur ek runnable demo ke saath samajhte hain. Yeh
book ka sabse important "internals" chapter hai.

## 2. Why does this exist?

RNN sequential the — training parallel nahi hoti thi, aur long-range dependencies fade
hoti thin. Transformer ka idea: **sab tokens ek saath process karo, aur har token ka
doosre tokens se direct "attention" connection ho**. Parallel training + full connectivity
= scale-up possible = modern LLMs. Architecture samajhne ka practical payoff: context
windows, KV-cache, attention-based debugging, fine-tuning decisions — sab isi mechanics
se aate hain.

## 3. Learning objectives

- Self-attention ka working model — Q, K, V ka role
- Scaled dot-product attention formula + softmax ka role
- Multi-head attention — kyun multiple "perspectives"
- Positional encoding — order ki information
- Encoder vs decoder vs decoder-only LLMs
- Full transformer block: attention + FFN + residuals + layer norm

## 4. Prerequisites

[NLP & Embeddings](nlp-embeddings.md) + [Neural Networks](neural-networks.md) +
[Probability](../mathematics/probability-statistics.md) (softmax).

## 5. Conceptual explanation

### Self-attention — core idea

Har token doosre tokens se poochta hai: "tum mere liye kitne relevant ho?" — aur answer ke
hisab se unki information ko **weighted mix** karta hai. Weight = attention score,
computed as **compatibility between two token representations**.

Example: *"The cat sat on the mat because **it** was soft."* — "it" ko "mat" par high
attention hona chahiye ("cat" nahi, kyunki mat soft hota hai). Attention yeh linkage
learn karta hai — no hand-coded grammar.

### Q, K, V — query, key, value

Har token ki embedding se teen different vectors project hote hain (learned weight
matrices se):

- **Query (Q):** "main kya dhoondh raha hoon?"
- **Key (K):** "mere paas kya offer hai?" (index/tag jaisa)
- **Value (V):** "meri actual content/identity" (jo carry hogi)

Matching: query↔key compatibility score → softmax → weights → values ka weighted sum.
Library analogy soch lo: Q = tumhari search query, K = har book ka index/label, V = book
ka content. Score high ho to content mix hota hai.

### Scaled dot-product attention

$$
\text{Attention}(Q, K, V) = \text{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}\right)V
$$

Step by step:

1. `QKᵀ` — har query ka har key ke saath dot product → score matrix (n×n).
2. `√d_k` scaling — dot products d_k ke scale par badhte hain; bina scale ke softmax
   saturate ho jaata hai (gradients vanish).
3. `softmax` — scores ko per-row probability distribution me (har query ki attention
   weights sum = 1).
4. `·V` — har token ki naye representation = saare values ka attention-weighted mix.

### Multi-head attention

Ek attention head = ek "perspective" (syntax? semantics? coreference?). **Multi-head:**
h, parallel heads chalate hain (apne W_q/W_k/W_v ke saath, dimension/h size), outputs ko
concat + project. Model ko ek saath multiple relationship types pakadne deti hai. LLMs me
dozens of heads per layer hote hain.

### Positional encoding

Attention ka by-design order-agnostic hai — "dog bites man" = "man bites dog". Isliye
position ki information inject karni padti hai: original transformer **sinusoidal
encodings** use karta hai; modern decoder LLMs mostly **RoPE (rotary position embeddings)**
— relative positions ko attention scores me bake karta hai. Context window extension
research ka bada part isi area ka hai.

### Transformer block — full stack

Ek decoder block:

```text
x → LayerNorm → Masked Multi-Head Self-Attention → + (residual)
  → LayerNorm → Feed-Forward (GELU MLP, 4× width) → + (residual)
```

- **Residual connections** — gradient highway (deep nets trainable rakhti hain).
- **LayerNorm** — stable activations.
- **FFN** — per-token transformation, parameters ka ~2/3 yahan hote hain.
- **Masked** attention — decoder me future tokens nahi dikhte (autoregressive training).

Stack karte jao (L layers, e.g., 32–100+) → final LayerNorm → **LM head** (linear +
softmax) → next-token probabilities. Yehi GPT-style architecture hai.

### Encoder vs decoder vs decoder-only

| Family | Attention | Use | Examples |
|---|---|---|---|
| Encoder-only | Bidirectional | Understanding: classification, embeddings | BERT, sentence-transformers |
| Encoder-decoder | Cross-attention | Seq2seq: translation, summarisation | T5, BART |
| **Decoder-only** | Causal (masked) | Generation | GPT, Llama, Mistral, Nemotron |

RAG ke embedding models encoder-family se aate hain; chat LLMs decoder-only hote hain —
tum RAG system me **dono** use karoge.

## 6. Internal working

Attention compute: n tokens × d_k dims — O(n²) memory/time in context length (long-context
ka cost yahi hai). Inference me **KV-cache**: har layer ke K/V store karte hain, next token
sirf apna Q compute karta hai — O(n²)→O(n) per token. Isi cache ki wajah se serving me
memory bandwidth bottleneck hota hai — [LLM fundamentals](llm-fundamentals.md) me detail.

## 7. Visual explanation

```mermaid
flowchart TB
    subgraph Input
        E["Token embeddings + positional info<br/>(n × d)"]
    end
    subgraph Attention["Multi-Head Self-Attention"]
        Q["Q = x·Wq"] & K["K = x·Wk"] & V["V = x·Wv"]
        S["Scores = QKᵀ / √d_k<br/>+ causal mask"]
        A["softmax → weights"] --> O["weighted sum of V"]
        Q & K --> S --> A
        V --> O
    end
    E --> Q & K & V
    O --> R1["residual + LayerNorm"]
    R1 --> FFN["Feed-Forward MLP<br/>(GELU)"]
    FFN --> R2["residual + LayerNorm"]
    R2 --> NEXT["× L blocks → LM head → next-token distribution"]
```

**Diagram kya batata hai:** ek transformer block ka data flow — embeddings se Q/K/V
projections, score computation, weighted mixing, phir FFN + residuals, aur L blocks ka
stack jo LM head me khatam hota hai.

![Self-Attention Q, K, V and Softmax Weights](../assets/diagrams/self-attention-qkv.svg)

**SVG illustration kya dikhata hai:** input matrix $X$ teen independent projections (`Q`, `K`, `V`) me split hota hai; `Q K^T / sqrt(d_k)` se attention weights bante hain (decoder me causal mask ke saath) aur `V` ke weighted sum se context-aware output milta hai.

## 8. Code demonstration — attention from scratch (numpy)

```python
# attention_demo.py — scaled dot-product attention, numpy only
import numpy as np

def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    x = x - x.max(axis=axis, keepdims=True)          # stability
    e = np.exp(x)
    return e / e.sum(axis=axis, keepdims=True)

def attention(Q, K, V, mask=None):
    d_k = Q.shape[-1]
    scores = Q @ K.T / np.sqrt(d_k)                  # (n, n)
    if mask is not None:
        scores = np.where(mask, scores, -1e9)        # causal mask
    weights = softmax(scores)
    return weights @ V, weights

if __name__ == "__main__":
    n, d_model, d_k = 4, 8, 4
    rng = np.random.default_rng(7)
    x = rng.normal(size=(n, d_model))                # token embeddings

    Wq, Wk, Wv = (rng.normal(size=(d_model, d_k)) for _ in range(3))
    Q, K, V = x @ Wq, x @ Wk, x @ Wv

    causal = np.tril(np.ones((n, n), dtype=bool))    # decoder mask
    out, w = attention(Q, K, V, mask=causal)
    print("attention weights (row=query, col=key):")
    print(np.round(w, 2))
    print("output shape:", out.shape)                # (4, 4)
```

## 9. Line-by-line explanation

- `x - x.max(...)` — softmax stability (overflow protection).
- `Q @ K.T / np.sqrt(d_k)` — scaled dot-product scores.
- `np.where(mask, scores, -1e9)` — causal masking: future tokens ka score -∞ jaisa →
  softmax me weight ~0. Yeh "autoregressive" ka mechanical implementation hai.
- `weights @ V` — weighted mixing: har token ki naye representation sabse aage ke tokens
  ke values ka blend (causal).

## 10. Execution aur 11. Expected output

```text
attention weights (row=query, col=key):
[[1.   0.   0.   0.  ]
 [0.45 0.55 0.   0.  ]
 [0.31 0.33 0.36 0.  ]
 [0.28 0.22 0.27 0.23]]
output shape: (4, 4)
```

Pattern dekho: row 1 me sirf token-0 (causal mask), baaki rows me weights distribute —
yahi "har token context dekh raha hai" ka numeric proof hai.

## 12. Practical application

- **Context window engineering:** attention O(n²) — bada context = memory/latency cost;
  chunking/reranking ke design decisions isi economics par based hain.
- **Model selection:** encoder (embeddings) vs decoder (generation) ka role split RAG me.
- **Fine-tuning understanding:** LoRA attention projections (Wq/Wk/Wv/Wo) ko target karta
  hai — ab tum jaante ho kaunse weights.
- **Debugging:** long-context "lost in the middle" behaviour — attention distribution ki
  samajh se explain hota hai.

## 13. Common mistakes

- **Q/K/V ko same samajhna** — teen alag learned projections hain; ek embedding se teen
  views bante hain.
- **Scaling skip karna** — √d_k ke bina softmax saturates; training unstable.
- **Encoder/decoder confusion** — embeddings ke liye decoder-only model use karna
  (bidirectional understanding missing) — sentence-transformers style encoders better.
- **Context length ko "free" samajhna** — cost + latency + attention dilution teeno
  badhte hain.

## 14. Performance aur security

- **Performance:** FlashAttention-style kernels memory-bound attention ko optimise karte
  hain; GQA/MQA (head sharing) serving memory bachata hai; speculative decoding latency
  kam karta hai.
- **Security:** attention weights ko "explanations" ke roop me over-trust na karo —
  interpretability signal hai, guarantee nahi; prompt injection contextual attention se
  exploit hota hai ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. `attention_demo.py` me n=6 karo aur mask ka effect verify karo (upper triangle 0).
2. Scaling hatao (`np.sqrt(d_k)` remove) — weights ka distribution kaise change hota hai?
3. Multi-head simulate karo: 2 heads (alag W matrices), outputs concat karke final linear
   pass — shape verify karo.
4. Manual softmax: logits [2.0, 1.0, 0.1] ka distribution compute karo paper pe, phir
   code se verify.

**Answers:** 2 — scores zyada extreme → weights sharper (softmax saturation). 3 — output
shape n×(2·d_k) → linear se n×d_model. 4 — [0.659, 0.242, 0.099] approx.

## 16. Interview Questions

**Q1. Self-attention ka formula aur har term ka role?**
*Answer:* softmax(QKᵀ/√d_k)·V — QKᵀ compatibility scores, √d_k scaling (softmax
saturation prevent), softmax per-row normalisation (attention weights), ·V weighted value
mixing. Multi-head = multiple parallel (Q,K,V) projections, concat + project.

**Q2. Decoder-only LLM me attention "masked" kyun?**
*Answer:* Autoregressive generation — next token predict karte waqt future tokens
available nahi hote. Causal mask softmax se future positions ko ~0 weight deta hai.
Training aur inference consistency isi se aati hai.

**Q3. KV-cache kya hai?**
*Answer:* Inference me har layer ke keys/values cache karne ka pattern — naye token ke
liye sirf uska Q/K/V compute hota hai, purane tokens dobara nahi. Per-token cost O(n)
ban jaata hai (O(n²) na). Cache memory = 2·layers·heads·head_dim·context·dtype — serving
memory budget ka main component.

**Q4. Residual connections kya deti hain?**
*Answer:* Identity path — gradients directly flow kar sakein (deep networks trainable),
sub-layer ko "incremental refinement" ka role. Transformers ke bina deep stacks
training-unstable hote. Pre-LayerNorm (`x + Sublayer(LN(x))`) ke saath milkar residual highways deep 70B+ layer stacks ko gradient explosions ke bina train hone deti hain.

**Q5. Transformer RNN se better kyun?**
*Answer:* Full parallelism (training), direct pairwise interactions (long-range
dependencies fade nahi hoti), scale-friendly — compute + data badhne par performance
smoothly badha (scaling laws). Trade-off yeh hai ki standard self-attention sequence length ke saath O(N^2) memory/compute leta hai jabki RNN O(1) inference state rakhta hai — KV-cache aur FlashAttention is gap ko bridge karte hain.

## 17. Quick Revision

- Q/K/V = query/key/value projections; softmax(QKᵀ/√d_k)V = attention.
- Multi-head = multiple perspectives; causal mask = autoregressive.
- Positional info (RoPE) order deta hai; residuals + norm = trainability.
- Encoder = understanding/embeddings; decoder-only = generation.
- O(n²) attention + KV-cache = context economics ka core.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Transformers & Attention">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Scaled dot-product attention me `Q K^T` ko `sqrt(d_k)` se divide kyun karte hain?",
        "options": ["Softmax saturation aur vanishing gradients rokne ke liye", "Sequence length double karne ke liye", "Weights ko negative banane ke liye"],
        "answer": 0,
        "explain": "Badi d_k par dot products ka variance badh jaata hai jisse softmax ek token par saturate ho jaata hai; sqrt(d_k) variance ~1 rakhta hai."
      },
      {
        "q": "Autoregressive LLM inference me KV-cache har new token generation ki complexity ko kya bana deta hai?",
        "options": ["O(n²) per token", "O(n) per token (purane K/V reuse karke)", "O(1) memory"],
        "answer": 1,
        "explain": "Purane tokens ke K aur V cache hone se naye token ko sirf apna Q/K/V compute karke cached K/V se attend karna padta hai."
      }
    ]
  }
  </script>
</div>

- [LLM Fundamentals](llm-fundamentals.md) — training/serving lifecycle
- [Embeddings & Vector Stores](../rag/embeddings-vector-stores.md) — encoder models ka use
- [Reliability & Observability](../production-ai/reliability-observability.md) — serving economics

## 19. References

- Attention Is All You Need — [arxiv.org/abs/1706.03762](https://arxiv.org/abs/1706.03762) (verified 2026-12-18)
- The Illustrated Transformer — [jalammar.github.io/illustrated-transformer](https://jalammar.github.io/illustrated-transformer/) (verified 2026-12-18)
- RoPE — [arxiv.org/abs/2104.09864](https://arxiv.org/abs/2104.09864) (verified 2026-12-18)
