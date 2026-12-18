---
title: Part 05 — Deep Learning & LLM Foundations
---

# Part 05 — Deep Learning & LLM Foundations

**Is part ka mission:** "LLM ko API se call karna" aur "LLM ko samajhna" — dono me experience
ka difference yahi banta hai. Jo engineer internals samajhta hai, wo: better prompts likhta
hai (tokenisation + context window samajhta hai), debugging me root cause dhoondhta hai
(hallucination = model behaviour, not bug), aur architecture decisions me confident hai
(embeddings vs fine-tuning vs RAG). Yeh part wo depth deta hai.

## Is part ke chapters

| Chapter | Kya seekhoge |
|---|---|
| [Neural Networks](neural-networks.md) | Neuron → layers → backprop → training loop → GPU basics |
| [NLP & Embeddings](nlp-embeddings.md) | Tokenisation, BoW/TF-IDF, word embeddings, RNN→attention ka evolution |
| [Transformers](transformers.md) | Self-attention, QKV, multi-head, encoder/decoder — full architecture |
| [LLM Fundamentals](llm-fundamentals.md) | Pretraining, fine-tuning, RLHF, context window, decoding, quantisation |

## The learning spine

```mermaid
flowchart LR
    NN["Neuron + layers<br/>(mechanics)"] --> NLP["Text → numbers<br/>(tokenise + embed)"] --> TF["Transformer<br/>(architecture)"] --> LLM["LLM lifecycle<br/>(pretrain → inference)"]
```

**Padhne ka tarika:** har chapter pichle ke upar khada hai. Neural nets skip karke
transformers padhoge to "attention" ko magic samjhoge — aur magic se debugging nahi hota.

## Is part ke baad tumhe kya hona chahiye

1. Ek 1-hidden-layer network ka forward pass manually compute kar sako.
2. Tokenisation ka real behaviour explain karo — "hello world" ka token count predict karo.
3. Self-attention ka Q/K/V flow diagram se explain karo.
4. Temperature/top-p ko probability model se justify karo (Part 03 se connect).
5. Pretraining vs instruction-tuning vs RLHF ka difference clearly batao.

**Shuru karo:** [Neural Networks →](neural-networks.md)
