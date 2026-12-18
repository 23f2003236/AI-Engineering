---
title: RAG Introduction
---

# RAG Introduction — Kya Hai, Kyun Zaroori Hai, Kaise Chalta Hai

## 1. Introduction

Chalo pehle samajhte hain ki RAG ki zaroorat aakhir padi hi kyun. Maan lo tumhare paas
10,000 company PDFs hain — policies, contracts, manuals. Tum ek LLM ko question dete ho:
"leave policy me medical leave kitne din ka hai?" Model ne jo bhi internet data par
training dekha, wohi jaanta hai — **tumhare private documents ka knowledge usse nahi milta**.
Yeh fundamental gap hai, aur isi ka solution Retrieval Augmented Generation hai: pehle
relevant information **retrieve** karo, phir usse LLM ke saamne **context** ki tarah
present karo, aur model usse padh kar grounded answer de. Ab dekhte hain ki yeh pipeline
internally kaise work karti hai.

## 2. Why does this exist?

LLM ki teen limitations RAG ka pura "why" hai:

1. **Knowledge cutoff + private data** — training data me tumhari files nahi hain.
2. **Hallucination** — knowledge missing ho to model confidently galat baat likh deta hai.
3. **No provenance** — "yeh answer kahan se aaya?" ka answer model ke paas nahi hota.

RAG teeno ko ek hi pattern se solve karta hai: **retrieve real text → put in context →
generate with citations**. Aur yeh sab **bina model train kiye** — isliye enterprise me
RAG hi default pattern hai.

## 3. Learning objectives

- RAG ka end-to-end data flow (ingestion + query paths)
- RAG vs fine-tuning vs prompt-only — decision framework
- Retrieval aur generation dono pipelines ke components
- Naive RAG ki typical failure modes (jo advanced chapters fix karte hain)

## 4. Prerequisites

[Embeddings](../deep-learning/nlp-embeddings.md), [Vector Databases](../databases/vector-databases.md),
[LLM Fundamentals](../deep-learning/llm-fundamentals.md).

## 5. Conceptual explanation

### Pipeline ka poora flow

```mermaid
sequenceDiagram
    participant U as User
    participant APP as RAG App
    participant VDB as Vector DB
    participant LLM as LLM (NVIDIA NIM)

    Note over APP,VDB: OFFLINE — Ingestion pipeline
    APP->>APP: parse → clean → chunk → embed
    APP->>VDB: store (vector + metadata)

    Note over U,LLM: ONLINE — Query path
    U->>APP: "medical leave kitne din?"
    APP->>VDB: embed + top-k search (filters)
    VDB-->>APP: chunks [policy.pdf c12, c13, ...]
    APP->>APP: context assembly + prompt template
    APP->>LLM: messages (system + context + question)
    LLM-->>APP: grounded answer + citations
    APP-->>U: answer + sources
```

**Diagram kya batata hai:** RAG do alag pipelines hain — **ingestion** (offline, async,
documents se vector store tak) aur **query** (online, per-question). Har layer ki apni
engineering hai; yeh part har block ko kholta hai.

### RAG vs alternatives — decision framework

| Approach | Kab use karein | Update speed | Cost | Citations |
|---|---|---|---|---|
| **Prompt-only** | Model already knows (general knowledge) | Instant | Lowest | Nahi |
| **RAG** | Private/fresh/changeable knowledge | Index update (minutes) | Medium | Yes |
| **Fine-tuning** | Behaviour/style/format, domain language | Retrain cycle | High | Hard |
| **Long-context dump** | Chhota corpus (<context limit) | Instant | High per-call | Yes-ish |

Practical default: **RAG first**. Fine-tuning RAG ke *replacement* nahi — combo use hota
hai (fine-tuned model + RAG context). Long-context ka trap: "context window 1M hai to
sab dump kar do" — cost, latency, aur attention dilution
([LLM fundamentals](../deep-learning/llm-fundamentals.md)) ke three hits.

### Retrieval pipeline — quality ka har block

1. **Parsing** — PDF/DOCX se clean text (tables, headers — sab messy).
2. **Chunking** — size/overlap/strategy (quality ka biggest lever!).
3. **Embedding** — semantic vectors (model choice matter karta hai).
4. **Indexing** — vector store + metadata (tenant, doc_id, seq).
5. **Retrieval** — top-k similarity (+ filters, hybrid, rerank).
6. **Generation** — context assembly + grounded prompt + citations.

### Generation pipeline

Context assembly rules: retrieved chunks ko **document order** me rakho (fragmented order
= confusing context), total budget context limit ke andar, source IDs preserve karo
(citations ke liye), aur dedupe (overlap chunks repeated aa sakte hain). Prompt template:
system rules (grounded-only, refusal path) + `<context>` delimited + question
([prompt engineering](../generative-ai/prompt-engineering.md)).

### Naive RAG ki failure modes — preview

In failures ko samajh lo — aage ke chapters inhi ke solutions hain:

| Failure | Cause | Fix (chapter) |
|---|---|---|
| Irrelevant top-k | weak embeddings/query mismatch | hybrid + rerank ([advanced retrieval](advanced-retrieval.md)) |
| Half-truncated answers | chunk size galat | chunking strategy ([next chapter](ingestion-chunking.md)) |
| Wrong facts | retrieval me answer hi nahi tha | eval metrics ([evaluation](evaluation-production.md)) |
| Injection attack | document me hidden instructions | security layer ([security](../production-ai/ai-security.md)) |
| Stale answers | re-ingestion missing | incremental ingestion ([evaluation chapter](evaluation-production.md)) |

## 6. Internal working

Retrieval quality = embedding quality × chunk quality × query representation. Ek bhi weak
ho to generation grounded nahi ho sakta — "garbage in, grounded garbage out". Isliye
production RAG teams retrieval metrics ko generation metrics se **pehle** tune karti hain.

## 7. Visual explanation

Anchor diagram (top of section) do paths dikhata hai. Ek aur important angle —
**context budget math**:

```text
Context window: 8k tokens
System prompt:      ~200 tokens
Retrieved chunks:   6 × ~400 = 2400 tokens   ← sweet spot (not 50 chunks!)
History (2 turns):  ~600 tokens
Question + format:  ~100 tokens
Total:             ~3300 → comfortable, quality preserved
```

More chunks ≠ better answers — relevance quality > raw volume.

## 8. Code demonstration — naive RAG end-to-end (mock embeddings, zero deps)

```python
# naive_rag.py — pura pipeline chhote scale pe, bina kisi API ke
import math
import re
from dataclasses import dataclass, field

@dataclass
class Chunk:
    doc_id: str
    chunk_id: str
    text: str
    vector: list[float] = field(default_factory=list)

# --- tiny deterministic "embedding": word-frequency vector (mock) ---
def embed(text: str, vocab: dict[str, int]) -> list[float]:
    vec = [0.0] * len(vocab)
    for w in re.findall(r"[a-z]+", text.lower()):
        if w in vocab:
            vec[vocab[w]] += 1.0
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]

def chunk_text(text: str, size: int = 120, overlap: int = 20) -> list[str]:
    text, out, start = text.strip(), [], 0
    while start < len(text):
        end = min(start + size, len(text))
        out.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return out

def cosine(a, b) -> float:
    return sum(x * y for x, y in zip(a, b))     # normalised vectors → dot = cosine

if __name__ == "__main__":
    docs = {
        "d1": ("Leave Policy", "Medical leave is 12 days per year. Sick leave beyond "
               "medical leave requires manager approval and HR documentation within "
               "3 days of return to work."),
        "d2": ("VPN Guide", "Install the VPN client, login with SSO, and connect to "
               "the internal network. VPN access is audited monthly."),
    }
    chunks: list[Chunk] = []
    vocab = {w: i for i, w in enumerate(sorted(
        {w for _, (_, t) in docs.items() for w in re.findall(r"[a-z]+", t.lower())}))}
    for doc_id, (title, text) in docs.items():
        for i, piece in enumerate(chunk_text(text)):
            chunks.append(Chunk(doc_id, f"{doc_id}-c{i}", piece, embed(piece, vocab)))

    query = "kitne din medical leave milta hai?"
    qv = embed(query, vocab)
    scored = sorted(((cosine(qv, c.vector), c) for c in chunks), key=lambda t: -t[0])
    top = scored[:2]

    context = "\n\n".join(f"[{c.doc_id}:{c.chunk_id}] {c.text}" for _, c in top)
    print("=== retrieved context ===")
    print(context)
    print("\n=== grounded prompt (LLM ko yeh jaata) ===")
    print(f"Answer using ONLY the context. Cite [doc:chunk].\n\nContext:\n{context}"
          f"\n\nQuestion: {query}")
```

## 9. Line-by-line explanation

- `embed` — mock embedding (word counts normalised): **real systems me transformer
  embedding model hota hai**, lekin pipeline shape same rehta hai.
- `chunk_text` — fixed-size + overlap ([next chapter](ingestion-chunking.md) me better
  strategies).
- `cosine` — normalised vectors par dot = cosine ([linear algebra](../mathematics/linear-algebra-essentials.md)).
- Context me `[doc:chunk]` IDs — citations ka data source.
- Final print = jo prompt LLM ko jaata — **retrieval aur generation ka contract**.

## 10. Execution aur 11. Expected output

```text
=== retrieved context ===
[d1:d1-c0] Medical leave is 12 days per year. Sick leave beyond medical leave
requires manager approval and HR documentation within 3 days of return to work.

[d1:d1-c1] ... (overlap tail)

=== grounded prompt (LLM ko yeh jaata) ===
Answer using ONLY the context. Cite [doc:chunk].

Context:
[d1:d1-c0] Medical leave is 12 days per year. ...

Question: kitne din medical leave milta hai?
```

Leave query ne **VPN document ko retrieve nahi kiya** — retrieval ka kaam hua. Ab LLM
sirf grounded answer karega (12 days + approval process), citations ke saath.

## 12. Practical application

- Project 03 (Document RAG Assistant) — real embeddings (NVIDIA/OpenAI-compatible ya
  local sentence-transformers) + Chroma ke saath.
- Project 04 (Production Hybrid RAG) — hybrid retrieval + reranking + evaluation.
- Enterprise: policy bots, support assistants, code-doc QA — same architecture.

## 13. Common mistakes

- **Retrieval ko assume karna kaam kar raha hai** — metrics ke bina RAG tuning blind hai.
- **Context me sab kuch dump** — dilution + cost; top-k tuned karo.
- **Chunk IDs/citations na rakhna** — trust + debugging dono kam.
- **Refusal path na dena** — model context ke bahar se jhoot bolega.

## 14. Performance aur security

- **Performance:** embedding cache, async ingestion, top-k + rerank latency budget
  (p95 < 2s typical target), streaming generation.
- **Security:** tenant filters server-side; document content untrusted (injection);
  PII handling in chunks ([security chapter](../production-ai/ai-security.md)).

## 15. Exercises

1. `naive_rag.py` me query change karke (VPN) — retrieval switch hona verify karo.
2. Chunk size 60 vs 120 vs 200 try karo — context quality ka difference note karo.
3. Top-k 1 vs 2 vs 3 — kaunsa context redundancy useful/noise hai?
4. Apne domain ke 10 questions + expected source chunks ki golden list likho (next
   chapters ke eval ka base).

**Answers:** 2 — chhota size = fragment context, bada = dilution; overlap boundary
answers protect karta hai. 3 — k=2–3 balanced; irrelevant chunks add noise → rerank
chapter ka topic.

## 16. Interview Questions

**Q1. RAG kya hai aur kyun needed hai?**
*Answer:* Retrieval-Augmented Generation — relevant private/fresh documents retrieve
karke LLM context me dena, grounded + cited answers ke liye. Solves: knowledge cutoff,
private data access, hallucination reduction, provenance — bina training ke.

**Q2. RAG vs fine-tuning — kab kaun?**
*Answer:* Knowledge (private, changing) → RAG (fast updates, citations). Behaviour
(style/format/domain tone) → fine-tuning. Common: combo. Fine-tuning se new facts
reliably inject nahi hote. Real production systems dono combine kar sakte hain: behavior/tool format fine-tune karke live factual citations RAG index se serve karo.

**Q3. RAG pipeline ke main components?**
*Answer:* Ingestion (parse → clean → chunk → embed → index) + query (embed → retrieve →
rerank → context assembly → grounded generation → citations). Har component measurable
retrieval/eval metrics se.

**Q4. Retrieval acha hai kaise confirm karoge?**
*Answer:* Golden set (questions → relevant chunks) pe precision@k/recall@k/MRR
([evaluation chapter](evaluation-production.md)); generation pe faithfulness/answer
relevance. Both layers measured separately. Agar `hit@5` low hai toh LLM prompt tweak karne se kuch nahi hoga — pehle chunking, BM25 fusion, ya query rewriting fix karo.

## 17. Quick Revision

![Hybrid RAG Pipeline: BM25 + Dense + RRF + Rerank](../assets/diagrams/rag-hybrid-pipeline.svg)

**SVG illustration kya dikhata hai:** production RAG ka full query path — query parallel me BM25 (exact IDs) aur Dense Search (semantics) run karti hai, RRF scale-free merge karta hai, reranker top-k refine karta hai (ya low score par refuse karta hai), aur LLM cited `[1] [2]` answer deta hai.

- RAG = retrieve + augment + generate; two pipelines (offline ingestion, online query).
- RAG-first for knowledge problems; fine-tune for behaviour; long-context dump = trap.
- Context budget: fewer, better chunks > volume.
- Citations + refusal path = trust engineering.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — RAG Introduction">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Private aur roz badalte company documents ke liye sabse pehla default kya hona chahiye?",
        "options": ["Full model pretraining", "RAG (Retrieval-Augmented Generation)", "Sirf temperature=0"],
        "answer": 1,
        "explain": "RAG fresh/private facts ko retrieval ke through inject karta hai bina weights retrain kiye, aur citations deta hai."
      },
      {
        "q": "Jab retrieval relevant chunk na dhoond paaye (low score), safe production system ko kya karna chahiye?",
        "options": ["Refusal return karna chahiye (grounded=False)", "Model ko guess karne dena chahiye", "Chunk size 10 kar dena chahiye"],
        "answer": 0,
        "explain": "Refusal gate hallucinations rokta hai jab retrieved context question ko support nahi karta."
      }
    ]
  }
  </script>
</div>

- [Ingestion & Chunking](ingestion-chunking.md) — next (quality ka biggest lever)
- [Embeddings & Vector Stores](embeddings-vector-stores.md)
- [Advanced Retrieval](advanced-retrieval.md) → [Evaluation & Production](evaluation-production.md)

## 19. References

- Lewis et al., RAG paper — [arxiv.org/abs/2005.11401](https://arxiv.org/abs/2005.11401) (verified 2026-12-18)
- pgvector / Chroma / FAISS docs — [vector databases chapter](../databases/vector-databases.md) me
- LlamaIndex RAG concepts — [docs.llamaindex.ai](https://docs.llamaindex.ai/en/stable/understanding/) (verified 2026-12-18)
