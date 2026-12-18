---
title: Python Data Structures
---

# Python Data Structures — Lists, Dicts, Sets aur Comprehensions

## 1. Introduction

AI Engineering me data hi data hai: chat messages ek **list of dicts**, document metadata
**dict**, unique tags **set**, retrieved chunks **list of tuples**. Jo banda structures me
comfortable hai, wo RAG pipelines aur agent state me naturally comfortable hoga. Is chapter
me structures ke internals + patterns ko proper depth me dekhte hain.

## 2. Why does this exist?

Wrong structure choose kiya to code slow aur buggy hota hai. Real example: tumne "kya yeh
chunk pehle process ho chuka hai?" check karne ke liye list use ki — `if chunk_id in
processed_ids:` — 10,000 documents pe har check O(n) hai. Set use karo: O(1). Ek line ka
difference, minutes vs milliseconds ka difference.

## 3. Learning objectives

- Strings, lists, tuples, dicts, sets ki operations aur time complexities
- List/dict/set comprehensions — sahi use
- Nested structures ko navigate aur transform karna
- Kya structure kab choose karna hai — decision framework

## 4. Prerequisites

[Python Fundamentals](python-fundamentals.md) — mutability ka model.

## 5. Conceptual explanation

### Strings — immutable text

```python
s = "AI Engineering Atlas"
words = s.split()                    # ['AI', 'Engineering', 'Atlas']
joined = "-".join(words)             # 'AI-Engineering-Atlas'
clean = "  padded  ".strip()         # 'padded'
replaced = s.replace("Atlas", "Book")
print(s.lower().startswith("ai"))    # True
print("atlas" in s.lower())          # True — substring check
```

Useful string methods jo AI text processing me roz aate hain: `splitlines()`, `strip()`,
`startswith()`/`endswith()`, `find()`/`index()`, `partition()`, `casefold()` (aggressive
lowercase for comparison), `encode("utf-8")`.

**Immutability ka implication:** har "modification" naya string banata hai — loop me `+=`
se O(n²) hota hai; `"".join(list)` use karo.

### Lists — ordered, mutable

```python
messages = [{"role": "user", "content": "hi"}]
messages.append({"role": "assistant", "content": "hello!"})
first = messages[0]
last = messages[-1]                  # negative indexing
window = messages[-5:]               # last 5 — sliding context window ka pattern!
messages.pop(0)                      # O(n) — head removal slow on big lists
from collections import deque
fast_window = deque(messages, maxlen=5)   # O(1) popleft — rolling window ke liye
```

Common operations aur complexity: `append` O(1), `insert(0, x)` O(n), `in` check O(n),
`sort` O(n log n). List slicing `a[start:stop:step]` — copies banti hain (references ki).

### Tuples — immutable records

```python
point = (3, 4)
lat, lon = point                     # unpacking
chunk_with_score = ("text...", 0.92, {"source": "doc7.pdf"})
text, score, meta = chunk_with_score
```

Tuples = fixed-shape records + dict keys ban sakte hain (hashable). Function se multiple
values return karna = tuple. AI code me `(chunk, score)` pairs retrieval ka standard shape hai.

### Dictionaries — the workhorse

```python
config = {
    "model": "llama-3.1-8b",
    "temperature": 0.7,
    "options": {"stream": True},
}
print(config.get("top_k", 40))          # safe access with default
config["max_tokens"] = 512              # insert/update
print("temperature" in config)          # key check — O(1)
for key, value in config.items(): ...   # iterate pairs
merged = {**defaults, **overrides}      # merge (overrides win)
```

Dict ka internal model: **hash table** — key ka hash → bucket. Isliye: keys hashable honi
chahiye (list nahi, tuple haan), lookup O(1) average, insertion order **preserve** hota hai
(Python 3.7+).

`defaultdict` aur `Counter` — collections module ke daily tools:

```python
from collections import defaultdict, Counter

docs_by_topic = defaultdict(list)
docs_by_topic["rag"].append("doc1.pdf")   # key missing? auto empty list

token_counts = Counter(["the", "cat", "the", "hat", "the"])
print(token_counts.most_common(2))        # [('the', 3), ('cat', 1)]
```

Counter text analysis ka instant tool hai — bag-of-words [NLP chapter](../deep-learning/nlp-embeddings.md)
me isi pe build hota hai.

### Sets — uniqueness + fast membership

```python
seen = set()
processed_ids.add("doc-7")            # add
if "doc-7" in processed_ids: ...      # O(1) check
tags_a, tags_b = {"rag", "sql"}, {"sql", "vector"}
print(tags_a & tags_b)                # intersection {'sql'}
print(tags_a | tags_b)                # union
print(tags_a - tags_b)                # difference {'rag'}
```

Deduplication pattern (order preserve karna ho):

```python
unique = list(dict.fromkeys(["rag", "sql", "rag"]))   # ['rag', 'sql']
```

### Comprehensions — Pythonic power

```python
# List comprehension
scores = [round(c[1], 2) for c in retrieved if c[1] > 0.5]

# Dict comprehension
model_costs = {m["id"]: m["price_per_token"] for m in models}

# Set comprehension
topics = {d["topic"] for d in documents}

# Nested — flatten + filter
all_tags = [tag for doc in docs for tag in doc["tags"]]

# Conditional expression inside
labels = ["long" if len(c) > 800 else "short" for c in chunks]
```

**Rule:** comprehension readability serve kare — 2 levels se zyada nested ho to normal
loops ya functions better hain.

### Nested structures — real AI data ka shape

```python
# Ek typical LLM API response (simplified)
response = {
    "id": "cmpl-123",
    "choices": [
        {
            "message": {"role": "assistant", "content": "RAG ek pattern hai..."},
            "finish_reason": "stop",
        }
    ],
    "usage": {"prompt_tokens": 24, "completion_tokens": 57, "total_tokens": 81},
}

content = response["choices"][0]["message"]["content"]
total = response["usage"]["total_tokens"]
```

Deep access fragile hota hai — ek key missing → `KeyError`. Defensive pattern:

```python
content = (
    response.get("choices", [{}])[0]
    .get("message", {})
    .get("content", "")
)
```

## 6. Internal working

- **List** = dynamic array of pointers; append amortized O(1) (capacity grow hota hai).
- **Dict/Set** = open-addressing hash tables; average O(1), worst O(n) (hash collisions).
- **Tuple** = fixed array; hashable if all elements hashable.
- **String** = immutable byte sequence (PEP 393 flexible storage) — ASCII-heavy strings
  memory-efficient.

## 7. Visual explanation

```mermaid
flowchart TD
    Q{"Kya chahiye?"} -->|ordered, changeable| L["list"]
    Q -->|ordered, fixed| T["tuple"]
    Q -->|key → value lookup| D["dict"]
    Q -->|uniqueness / membership| S["set"]
    Q -->|immutable text| ST["str"]
    L --> L2["indices + slicing + deque for windows"]
    D --> D2["get() with default, defaultdict, Counter"]
    S --> S2["intersection/union for comparisons"]
```

**Diagram kya batata hai:** structure selection ka decision tree. 80% time answer inhi paancho
me se aata hai.

## 8. Code demonstration — chunking utilities

```python
# chunk_utils.py — text processing structures ka practical use
def split_sentences(text: str) -> list[str]:
    """Naive sentence splitter (production me regex/NLP libs use hoti hain)."""
    sentences = []
    for part in text.replace("! ", "!\n").replace(". ", ".\n").split("\n"):
        part = part.strip()
        if part:
            sentences.append(part)
    return sentences

def dedup_keep_order(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))

def top_k(pairs: list[tuple[str, float]], k: int) -> list[tuple[str, float]]:
    """(text, score) pairs me se best k — retrieval ka core operation."""
    return sorted(pairs, key=lambda p: p[1], reverse=True)[:k]

if __name__ == "__main__":
    text = "RAG retrieval karta hai. LLM answer deta hai! Context matters."
    sents = split_sentences(text)
    print(sents)
    print(dedup_keep_order(["a", "b", "a", "c", "b"]))
    scored = [("chunk1", 0.31), ("chunk2", 0.87), ("chunk3", 0.65)]
    print(top_k(scored, 2))
```

## 9. Line-by-line explanation

- `text.replace(...).replace(...).split("\n")` — chaining transforms; intermediate strings
  bante hain (chhote texts ke liye fine).
- `dict.fromkeys(items)` — keys unique hone ke saath insertion order preserved; O(n).
- `sorted(pairs, key=lambda p: p[1], reverse=True)` — score par descending sort; `[:k]`
  slice se top-k. (Bade data ke liye `heapq.nlargest(k, pairs, key=...)` — O(n log k).)

## 10. Execution aur 11. Expected output

```text
['RAG retrieval karta hai.', 'LLM answer deta hai!', 'Context matters.']
['a', 'b', 'c']
[('chunk2', 0.87), ('chunk3', 0.65)]
```

## 12. Practical application

- **Chat apps:** messages list + deque(maxlen) rolling window.
- **RAG:** chunks list, `(chunk, score)` tuples, `set` for processed ids, `Counter` for
  token stats.
- **Agents:** state dict + tool registry dict (`name → callable`).
- **Config:** nested dicts + merge pattern; later Pydantic models inhi ko validate karte hain.

## 13. Common mistakes

- **List me membership checks** — hot path me `in list` O(n); set banao.
- **Slicing assumption** — `a[:1000]` naya list banata hai (memory copy) — bade lists me
  generators (`islice`) better.
- **Dict key as mutable object** — unhashable type error; tuple/string use karo.
- **Nested loop comprehension me flat padhna** — order of `for` clauses: pehla outer loop.
- **`defaultdict` ka accidental key creation** — `dd[key]` check ke liye bhi key bana deta
  hai; pure check ke liye `key in dd`.

## 14. Performance aur security

- **Performance:** `in` hot loops → set; join for strings; `heapq` for streaming top-k.
- **Security:** JSON parsing user data se aata hai — size limits lagao; deeply nested JSON
  par parser DoS possible hai (`json.loads` default depth unlimited-ish; input truncation
  karo). Secrets kabhi dict-logging me mat daalo.

## 15. Exercises

1. `word_freq(text)` likho — Counter se top-5 words return kare (punctuation ignore).
2. Rolling window: deque(maxlen=3) me messages daalo aur print karo — behavior samjho.
3. Nested dict se saare string values recursively collect karo.
4. `top_k` ko `heapq.nlargest` se likho aur 100k random pairs pe timing compare karo.

**Answers (verification):**

```python
import re
from collections import Counter
from heapq import nlargest

def word_freq(text):
    words = re.findall(r"[a-z]+", text.lower())
    return Counter(words).most_common(5)

def all_strings(obj):
    out = []
    if isinstance(obj, dict):
        for v in obj.values(): out.extend(all_strings(v))
    elif isinstance(obj, list):
        for v in obj: out.extend(all_strings(v))
    elif isinstance(obj, str):
        out.append(obj)
    return out

def top_k_heap(pairs, k):
    return nlargest(k, pairs, key=lambda p: p[1])
```

## 16. Interview Questions

**Q1. List aur tuple me difference?**
*Answer:* List mutable, tuple immutable; tuples hashable (dict keys), fixed shape records
ke liye; lists dynamic collections. Immutable data ke accidental changes se bhi bachata hai. Large read-only loops me tuple slightly kam memory leta hai, aur dictionary/set keys sirf hashable tuples (no nested mutable lists inside) ban sakte hain.

**Q2. Dict internally kaise kaam karta hai?**
*Answer:* Hash table — key ka hash bucket select karta hai, collision open addressing se
resolve hota hai; average O(1) get/set; insertion order 3.7+ se guaranteed. Adversarial hash-collision DoS rokne ke liye Python randomized SipHash use karta hai aur compact tables memory overhead ~30% kam rakhte hain.

**Q3. Comprehension vs loop — kab kya?**
*Answer:* Simple transform/filter → comprehension readable. Complex logic (nested
conditions, side effects) → loop/function. Performance similar hoti hai; readability rule hai. Bahut bade datasets par list comprehension poora array RAM me build karta hai jabki generator expression `(x for x in src)` streaming O(1) memory deta hai.

**Q4. Set ka real use case AI system me?**
*Answer:* Deduplication (document dedupe, seen-URLs in crawlers/agents), fast membership
(permission checks, processed-ids), and tag overlap analysis (set operations). Set lookup O(1) average rehta hai versus list `in` O(N) — million chunk deduplication hashes me `set` milliseconds vs minutes ka farak laata hai.

## 17. Quick Revision

- list (ordered mutable), tuple (immutable record), dict (hash map, ordered), set (unique).
- Membership hot path → set; string build → join; rolling window → deque.
- Comprehensions: 1-2 levels max; nested data defensive access with `.get()`.
- `collections` module (defaultdict, Counter, deque) roz ka toolkit hai.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Python Data Structures">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "100,000 IDs me `x in container` check sabse fast kis structure par hota hai?",
        "options": ["`set` / `dict` — O(1) average hash lookup", "`list` — O(1) lookup", "`tuple` — O(log n)"],
        "answer": 0,
        "explain": "Lists/tuples do O(n) linear scan; sets and dicts use hash tables for O(1) average membership checks."
      }
    ]
  }
  </script>
</div>

- [OOP](oop.md) — dataclasses in structures ko model banate hain
- [NLP & Embeddings](../deep-learning/nlp-embeddings.md) — text structures ka ML use
- [Ingestion & Chunking](../rag/ingestion-chunking.md) — yahi utilities RAG me chalti hain

## 19. References

- Python data structures tutorial — [docs.python.org/3/tutorial/datastructures.html](https://docs.python.org/3/tutorial/datastructures.html) (verified 2026-12-18)
- collections module — [docs.python.org/3/library/collections.html](https://docs.python.org/3/library/collections.html) (verified 2026-12-18)
