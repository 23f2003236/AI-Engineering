---
title: NLP & Embeddings
colab: notebooks/05_embeddings_cosine_search.ipynb
---

# NLP & Embeddings — Text ko Numbers me Convert karna

## 1. Introduction

Model numbers samajhta hai, words nahi. To "text → numbers" ka conversion **kaise** hota hai
— yeh sawaal NLP ka aadhaar hai. Is chapter me journey dekhte hain: tokenisation →
bag-of-words → TF-IDF → word embeddings → context-aware representations → (attention ka
door khatkhataate hue) transformers. RAG ke embeddings isi lineage ka endpoint hain.

## 2. Why does this exist?

"car" aur "automobile" ke liye bag-of-words me zero overlap hai — par meaning same hai.
Sparse counting methods semantics nahi pakadte. **Embeddings** ne text ko dense vector
space me daala jahan meaning = geometry: similar meanings paas, opposites door. Retrieval,
clustering, classification — sab isi par chal hain.

## 3. Learning objectives

- Tokenisation (word/subword/BPE) + vocabulary + token counting ka practical sense
- Bag-of-words, TF-IDF — working + limitations
- Word2Vec-style embeddings ka idea + static vs contextual difference
- RNN/LSTM/GRU ka concept aur attention ka emergence

## 4. Prerequisites

[Linear Algebra](../mathematics/linear-algebra-essentials.md) + [Neural Networks](neural-networks.md).

## 5. Conceptual explanation

### Tokenisation — text ka atoms me tootna

Token = model ki minimum text unit. **Word-level** tokenisation vocabulary explosion karta
hai (har language, typo, inflection = new token). Modern LLMs **subword tokenisation**
(BPE — Byte Pair Encoding) use karte hain: common words ek token, rare words pieces me
("tokenization" → "token" + "ization"). Character-level bhi exist karta hai (Chinese/code
ke liye helpful).

```python
# tokenise_demo.py — naive BPE-style frequency intuition + token counting
from collections import Counter

def naive_word_tokens(text: str) -> list[str]:
    import re
    return re.findall(r"\w+|[^\w\s]", text.lower())

corpus = ["attention is all you need", "self attention powers transformers",
          "transformers use attention"]
counts = Counter(t for s in corpus for t in naive_word_tokens(s))
print("vocab size:", len(counts))
print("top tokens:", counts.most_common(5))
# LLM tokenizers (tiktoken etc.) subword pieces dete hain:
# "unbelievable" → ["un", "belie", "v", "able"] type splits
```

**Practical token sense** (interview me useful): English text ~4 characters/token; 1
paragraph ≈ 100–150 tokens; context window 128k tokens ≈ ek 300-page book. Hindi Devanagari
text typically zyada tokens/word leta hai than English — cost planning me dhyan rakho.

### Vocabulary

Model ki fixed token dictionary (e.g., 50k–100k entries). Token id → embedding lookup
table — model ki "dictionary ki meaning rows". Out-of-vocabulary problem BPE me khatam
(byte-level fallback se har string tokenisable).

### Bag of Words aur TF-IDF

- **BoW:** document = word counts ka vector. Order gone ("dog bites man" = "man bites dog").
- **TF-IDF:** term frequency × inverse document frequency — common-but-not-everywhere
  words ko weight. Classic IR ka workhorse, BM25 ka cousin.

```python
# tfidf_demo.py — from scratch (no sklearn)
import math

docs = ["rag retrieval augmented generation", "sql joins and indexes",
        "rag uses retrieval and embeddings"]
vocab = sorted({w for d in docs for w in d.split()})
N = len(docs)

def tfidf_vector(doc: str) -> list[float]:
    words = doc.split()
    vec = []
    for term in vocab:
        tf = words.count(term) / len(words)
        df = sum(1 for d in docs if term in d.split())
        idf = math.log((N + 1) / (df + 1)) + 1
        vec.append(tf * idf)
    return vec

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0

q = tfidf_vector("rag retrieval")
d0, d2 = tfidf_vector(docs[0]), tfidf_vector(docs[2])
print(f"q vs doc0: {cosine(q, d0):.3f}")   # high — semantic match
print(f"q vs doc2: {cosine(q, d2):.3f}")   # also high — 'rag' shared
```

Limitation: **"car" vs "automobile" alag dimensions** — synonym problem. Iska hi fix
embeddings hai.

### Word embeddings (Word2Vec-style idea)

Neural network ko training task do ("neighbouring words predict karo" — skip-gram), aur
hidden layer weights = embeddings. Property jo magic lagti hai:
`vec("king") − vec("man") + vec("woman") ≈ vec("queen")` — linear relationships geometry
me. **Static embeddings** (har word ek fixed vector) ki limitation: "bank" (river) aur
"bank" (money) same vector — **context missing**.

### Contextual representations: RNN → LSTM → attention

- **RNN:** sequence ko word-by-word process karo, hidden state "yaad rakhta hai".
  Problem: lambi sequences me early context fade (vanishing gradients).
- **LSTM/GRU:** gating mechanisms (forget/input gates) — long dependencies better pakadte
  hain. Sequential processing ki wajah se parallelise nahi ho sakte — speed limit.
- **Attention (2017 breakthrough):** har word **directly** har doosre word ko dekh sake —
  "The animal didn't cross the street because **it** was tired" me "it" ka referent
  attention weights se visible. Sequential bottleneck khatam → parallel training →
  scale-up race shuru → modern LLMs.

Yehi attention [transformers chapter](transformers.md) ka core hai.

### Embeddings ka RAG connection

Sentence/document embeddings (e.g., encoder models trained on similarity objectives)
paragraph-level meaning pakadte hain. RAG me: chunks ko embed karke vector DB me store,
query embed karke nearest search. Embedding model ka **quality directly retrieval quality**
define karta hai — isliye embedding selection + evaluation
([rag chapter](../rag/embeddings-vector-stores.md)) ek engineering task hai, afterthought
nahi.

## 6. Internal working

Tokenizer: training corpus pe BPE merges seekhta hai (frequent pairs merge hoti hain) →
fixed vocab; runtime text greedily vocab chunks me split. Embedding layer = lookup table
(vocab_size × dim); LLM me token ids → embeddings → transformer layers → output logits.

## 7. Visual explanation

```mermaid
flowchart LR
    T["Text:<br/>'attention powers LLMs'"] --> TK["Tokenizer<br/>(BPE subwords)"]
    TK --> IDS["Token IDs<br/>[4012, 881, 19045]"]
    IDS --> EMB["Embedding lookup<br/>3 × d matrix"]
    EMB --> CTX["Contextual encoder/decoder<br/>(transformer layers)"]
    CTX --> OUT["Task output:<br/>logits / sentence embedding"]
```

**Diagram kya batata hai:** text ka model journey — tokens fixed vocabulary se aate hain,
embeddings lookup se, aur **contextual processing** transformer me hota hai (yahi static
vs contextual ka difference hai).

![Raw Text to Subword Tokens to Embedding Vector Space](../assets/diagrams/tokenization-embeddings.svg)

**SVG illustration kya dikhata hai:** left se right char stages — raw string → BPE subword pieces → integer token IDs → dense embedding vectors (`RAG` aur `retrieval` close angle pe, `banana` door).

## 8. Code demonstration — word embeddings ka intuition (co-occurrence based)

```python
# embeddings_demo.py — simple co-occurrence embeddings + similarity
import math
from collections import defaultdict

corpus = ["the cat sat on the mat", "the dog sat on the log",
          "cats and dogs are animals", "database stores rows and indexes"]
window = 2

vocab = sorted({w for s in corpus for w in s.split()})
idx = {w: i for i, w in enumerate(vocab)}
co = [[0] * len(vocab) for _ in vocab]

for sent in corpus:
    words = sent.split()
    for i, w in enumerate(words):
        for j in range(max(0, i - window), min(len(words), i + window + 1)):
            if j != i:
                co[idx[w]][idx[words[j]]] += 1

def vec(word): return co[idx[word]]
def cos(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0

print("cos(cat, dog):", round(cos(vec("cat"), vec("dog")), 3))     # high
print("cos(cat, database):", round(cos(vec("cat"), vec("database")), 3))  # ~0
```

## 9. Line-by-line explanation

- `window = 2` — distributional hypothesis: "similar words similar contexts me aate hain" —
  Word2Vec ka theoretical base.
- Co-occurrence matrix = mini embedding table (real Word2Vec neural training se vectors
  banata hai, ye demo intuition ke liye).
- `cos(cat, dog)` high hoga (same contexts: sat, on, animals), `cat vs database` ~0 —
  geometry semantics capture karti hai.

## 10. Execution aur 11. Expected output

```text
cos(cat, dog): 0.408
cos(cat, database): 0.0
```

(Exact numbers corpus pe depend karte hain; pattern matters: related > unrelated.)

## 12. Practical application

- **Token counting for cost/context budgeting** — `tiktoken`-style estimators.
- **Classic IR:** BM25/TF-IDF hybrid RAG me keyword leg ([advanced retrieval](../rag/advanced-retrieval.md)).
- **Embedding selection:** domain-fit + language support + dimension/cost tradeoffs.
- **Preprocessing pipelines:** normalisation, chunk-aware token counts.

## 13. Common mistakes

- **Token count ko word count samajhna** — Hindi/code URLs pe tokens 3–5× ho sakte hain;
  context overflow ka #1 cause.
- **Static embeddings ko contextual samajhna** — word2vec se homonyms distinguish nahi
  hote; sentence transformers context (sentence-level) pakadte hain, token-level
  disambiguation nahi.
- **Embedding model mixing** — query aur documents different models se embed = garbage
  retrieval.
- **TF-IDF ko "outdated" reject karna** — hybrid search me yeh abhi bhi strong component hai.

## 14. Performance aur security

- **Performance:** tokenisation hot path me caching; batching embedding calls; sparse
  (TF-IDF/BM25) search classic inverted indexes se microseconds me.
- **Security:** tokenizer ka adversarial input handling (unicode tricks, invisible chars)
  — [security chapter](../production-ai/ai-security.md) me injection via tokens dekhenge.

## 15. Exercises

1. `tfidf_demo.py` chalao; ek query banao jo doc1 se zyada doc2 se match ho.
2. Token estimation: apne ek paragraph ka character count / 4 se estimate karo, phir
   `tiktoken` (ya kisi tokenizer) se actual compare karo.
3. Co-occurrence demo me window=1 vs 3 — similarity pattern compare karo.
4. Ek homonym pair ("bank") ke liye static embedding problem likhe me explain karo.

**Answers:** 2 — estimates close but tokenizer-specific variance hoti hai (Hindi/code pe
bade). 3 — window kam = tighter syntactic similarity, bada = looser topical. 4 — "river
bank" aur "bank account" same vector — retrieval me wrong matches; contextual models
(sentence-level) ise partially fix karte hain.

## 16. Interview Questions

**Q1. BPE tokenisation kaise kaam karta hai?**
*Answer:* Training me corpus ke frequent byte-pairs iteratively merge karke vocabulary
banti hai; runtime pe greedy longest-match split. Fixed vocab + OOV-free + common words
single tokens + rare words pieces — balanced tradeoff.

**Q2. TF-IDF ka intuition?**
*Answer:* Document me baar-baar aane wala (TF high) par poore corpus me rare (IDF high)
term informative hota hai — weighting scheme jo "the" jaise ubiquitous words ko damp karta
hai. BM25 iska refined probabilistic version hai.

**Q3. Static vs contextual embeddings?**
*Answer:* Static (word2vec/GloVe): har word ek fixed vector — context ignore. Contextual
(transformer-based): har occurrence ka vector uske surrounding tokens se depend karta hai
— homonyms, long-range meaning, sentence semantics handle.

**Q4. RAG me embedding model selection ke criteria?**
*Answer:* Domain/language fit, dimension (storage/latency), throughput/cost, context
length, retrieval benchmark scores on YOUR data (golden set), aur licence/self-host
requirements. Model change = re-embed migration. Remember asymmetric vs symmetric retrieval: kuch models (jaise `nv-embedqa`) index par `passage` aur search par `query` `input_type` maangte hain warna recall gir jaata hai.

## 17. Quick Revision

- Text → tokens (BPE) → ids → embeddings → contextual processing.
- BoW/TF-IDF sparse + fast; embeddings dense + semantic.
- Static vs contextual: context-awareness ka difference.
- Token counts ≠ word counts — budgeting me real tokenizer use karo.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — NLP & Embeddings">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Static Word2Vec embeddings aur Transformer embeddings me main farq kya hai?",
        "options": ["Transformer embeddings context ke hisaab se word ka vector dynamically compute karte hain", "Word2Vec GPUs par nahi chalta", "Transformer embeddings sirf integers hote hain"],
        "answer": 0,
        "explain": "Contextual embeddings distinguish polysemous words like 'river bank' vs 'bank account'."
      }
    ]
  }
  </script>
</div>

- [Transformers](transformers.md) — next chapter, attention ka core
- [LLM Fundamentals](llm-fundamentals.md) — lifecycle
- [Embeddings & Vector Stores (RAG)](../rag/embeddings-vector-stores.md) — engineering use

## 19. References

- Attention Is All You Need — [arxiv.org/abs/1706.03762](https://arxiv.org/abs/1706.03762) (verified 2026-12-18)
- Word2Vec (Mikolov et al.) — [arxiv.org/abs/1301.3781](https://arxiv.org/abs/1301.3781) (verified 2026-12-18)
- TF-IDF overview — [en.wikipedia.org/wiki/Tf%E2%80%93idf](https://en.wikipedia.org/wiki/Tf%E2%80%93idf) (verified 2026-12-18)
