---
title: Tokenization Deep Dive (BPE from Scratch)
description: How Byte-Pair Encoding (BPE) builds vocabularies, tokenizes multilingual/code text, and why token bugs happen in LLMs.
tags: [deep-learning, llm, nlp]
status: evergreen
difficulty: intermediate
colab: notebooks/05_bpe_tokenization.ipynb
---

# ✂️ Tokenization Deep Dive — BPE Scratch Se Samjho

## 1. Problem Pehle
LLMs words ya characters par nahi, **subword tokens** par train hote hain. Kyun? Word vocab millions me chali jaati hai aur unknown words (`OOV`) fail hote hain; character sequence 5× lambi ho jaati hai (O(n²) attention me bahut mehenga!). **BPE (Byte-Pair Encoding)** dono ka sweet spot deta hai.

## 2. Internal Working of BPE
1. Text ko UTF-8 bytes (0..255 base tokens) me convert karo.
2. Corpus me jo adjacent pair sabse zyada baar saath aata hai, use merge karke ek naya token ID do (`256`, `257`, ...).
3. Target vocab size (e.g. `32k`–`128k`) tak repeat karo.
4. Runtime encoding me learned merge rules ko priority order me apply karo!

```mermaid
flowchart LR
    Str["'banana bandana'"] --> Bytes["UTF-8 Bytes [98, 97, ...]"]
    Bytes --> Count["Count Most Frequent Pair ('a','n')"]
    Count --> Merge["Create New ID 256='an'"]
    Merge --> Repeat["Repeat until vocab_size"]
```

## 3. Hands-on Code (Runnable Mini-BPE Trainer & Encoder)

```python
from collections import Counter

def get_stats(ids: list[int]) -> Counter[tuple[int, int]]:
    return Counter(zip(ids, ids[1:]))

def merge_pair(ids: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
    out, i = [], 0
    while i < len(ids):
        if i + 1 < len(ids) and (ids[i], ids[i + 1]) == pair:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out

def train_bpe(text: str, num_merges: int = 5) -> tuple[list[int], dict[tuple[int, int], int]]:
    ids = list(text.encode("utf-8"))
    merges: dict[tuple[int, int], int] = {}
    for idx in range(num_merges):
        stats = get_stats(ids)
        if not stats:
            break
        best = stats.most_common(1)[0][0]
        new_id = 256 + idx
        ids = merge_pair(ids, best, new_id)
        merges[best] = new_id
    return ids, merges

if __name__ == "__main__":
    sample = "rag retrieval rag rerank rag retrieval"
    compressed, rules = train_bpe(sample, num_merges=6)
    print("Original bytes:", len(sample.encode("utf-8")), "-> BPE tokens:", len(compressed))
    print("Learned merge rules:", rules)
```

## 4. Production Notes & Quirks
- **Trailing whitespace trap:** `"hello "` alag token sequence ban sakta hai `"hello"` se — prompt templates me trailing spaces avoid karo!
- **Hindi/Devanagari & Code cost:** English me ~4 chars/token; Hindi/Devanagari ya URLs me ~1.5–2 chars/token → context budget me token count hamesha real tokenizer se check karo.

## 5. Interview Q&A

**Q1. Character ya word tokenization ke bajaye subword BPE kyun use karte hain?**
*Answer:* Fixed bounded vocab + zero OOV (byte fallback) + common words single tokens rehte hain, jisse sequence length aur attention compute balanced rehta hai. Trade-off yeh hai ki non-English scripts aur unusual formatting me BPE zyada subword chunks bana kar token budget aur prefill latency 2x–4x badha sakta hai.

**Q2. LLMs spelling/character-counting ("how many r in strawberry") me kyun struggle karte hain?**
*Answer:* Model `"straw"` aur `"berry"` integer token IDs dekhta hai, individual characters nahi — character-level reasoning token boundaries ke andar hidden hoti hai. Solution ke liye exact string inspection, regex, ya code-interpreter tool offload karna chahiye instead of expecting autoregressive subword attention to count characters.

## 6. Interactive Quiz

<div class="atlas-quiz" data-title="Tokenization Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Byte-level BPE unknown/rare words aur emojis par fail kyun nahi hota?",
        "options": ["Base vocabulary sabhi 256 UTF-8 bytes cover karti hai", "Unknown words delete ho jaate hain", "Har sentence word dictionary me hota hai"],
        "answer": 0,
        "explain": "256 raw UTF-8 bytes always exist in the vocab, ensuring 0 OOV errors."
      }
    ]
  }
  </script>
</div>

**Related:** [NLP & Embeddings](nlp-embeddings.md) · [Transformers](transformers.md) · [Local LLMs](../local-llms/index.md)
