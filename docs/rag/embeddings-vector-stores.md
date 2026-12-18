---
title: Embeddings & Vector Stores (RAG)
---

# RAG Embeddings & Vector Stores — Retrieval Engine ko Jodna

## 1. Introduction

Chunks ready hain — ab unhe **semantic vectors me convert** karke searchable index me
daalna hai, aur query time pe retrieved chunks ko **context assembly** ke through LLM tak
pahunchana hai. Yeh chapter RAG pipeline ka runtime core hai — embedding model selection,
vector store integration, aur retrieval function ka engineering.

## 2. Why does this exist?

"Embedding model" aur "vector store" dono ka ek hi purpose hai: **question aur answer
chunks ko ek common space me laana jahan similarity = relevance.** Model choice (quality,
dimension, language support, cost) aur store choice (index type, filtering, ops) retrieval
quality + latency define karte hain — RAG ke do sabse impactful engineering decisions
yahi hain.

## 3. Learning objectives

- Embedding model selection criteria + real API/local options
- Retrieval function design: embed query → search → filter → assemble
- Context assembly: ordering, dedupe, budget
- FAISS/Chroma/pgvector integration patterns (working code)

## 4. Prerequisites

[Linear algebra: cosine](../mathematics/linear-algebra-essentials.md) +
[Vector databases](../databases/vector-databases.md) + [Chunking](ingestion-chunking.md).

## 5. Conceptual explanation

### Embedding model selection

Criteria (priority order):

1. **Retrieval quality apne data pe** — benchmark on your golden set (MTEB scores general
   signal hain, domain ka apna test decisive hai).
2. **Language support** — Hinglish/Hindi docs? Model cross-lingual hai?
3. **Dimension** — 384 (small/fast) vs 768 vs 1536+ (storage/latency cost).
4. **Max input length** — chunk size se match hona chahiye.
5. **Provider/cost/licence** — hosted API (NVIDIA catalogue me embedding models jab
   available hon — [catalog verify](../nvidia-nim/nvidia-setup.md) karo) vs local
   (sentence-transformers — free, private, CPU-runnable).

Local option (dev/testing ke liye bahut useful — no API key):

```python
# pip install sentence-transformers
from sentence_transformers import SentenceTransformer
model = SentenceTransformer("all-MiniLM-L6-v2")    # 384-dim, CPU-fast
vecs = model.encode(["medical leave is 12 days", "vpn connect guide"])
```

(Verified pattern; exact version pinning project requirements me karo. Production me
apne golden set pe evaluate karke choose karo.)

### Retrieval function — runtime core

```python
async def retrieve(question: str, k: int = 5, tenant_id: str = "...") -> list[Chunk]:
    q_vec = await embedder.embed(question)
    hits = await vector_store.search(q_vec, k=k, filters={"tenant_id": tenant_id})
    return dedupe_and_order(hits)          # document order + overlap dedupe
```

Har step ka contract: query embedding **same model** (jo indexing me use hua); filters
server-side (tenant!); k tuning — retrieval recall ke liye thoda bada, context budget ke
liye rerank/trim.

### Context assembly — retrieval se prompt tak

```python
def assemble_context(hits: list[Chunk], max_tokens: int = 2400) -> str:
    blocks, used = [], 0
    for h in sorted(hits, key=lambda c: (c.doc_id, c.seq_no)):   # document order!
        block = f"[{h.doc_id}:{h.chunk_id}] {h.text}"
        if used + h.token_count > max_tokens:
            break                                                # budget guard
        blocks.append(block)
        used += h.token_count
    return "\n\n".join(blocks)
```

Rules: (1) **document order** me pieces (fragmented order confusing); (2) budget guard
(context window economics); (3) exact-duplicate chunks drop (overlap artifacts); (4)
citations ke liye IDs preserve.

### Vector store integration — teeno patterns

| Store | Pattern | Best for |
|---|---|---|
| **Chroma** | embedded client, `collection.add/query` | prototyping, small apps |
| **FAISS** | in-process index, persistence manual | research/batch, ultra-fast ANN |
| **pgvector** | SQL tables + `<=>` operator | production (Postgres infra ke saath) |

pgvector ka winning argument: metadata (tenant, status, version) + vectors + transactions
ek hi DB me — [vector databases chapter](../databases/vector-databases.md) me full
comparison.

## 6. Internal working

Query-time latency decomposition (typical): embed call 50–150ms (API) / 5–20ms (local) +
vector search 10–100ms + rerank 100–500ms + LLM first token ~300–1000ms. Retrieval layer
optimisations: query embedding cache (repeat queries), ANN params tune, batch inserts at
ingestion.

## 7. Visual explanation

```mermaid
sequenceDiagram
    participant Q as Question
    participant E as Embedder
    participant V as Vector store
    participant A as Assembler
    participant L as LLM

    Q->>E: "medical leave kitne din?"
    E->>V: query vector (same model as indexing)
    V->>V: top-k ANN search + tenant filter
    V-->>A: hits (id, score, text, meta)
    A->>A: dedupe + doc-order + budget trim
    A-->>L: <context> + question (citations embedded)
    L-->>Q: grounded answer + [doc:chunk] cites
```

## 8. Code demonstration — Chroma-based mini RAG retriever

```python
# rag_retriever_demo.py — pip install chromadb (local persistence, no server)
import chromadb

client = chromadb.Client()                      # ephemeral (test); PersistentClient for disk
col = client.get_or_create_collection("docs", metadata={"hnsw:space": "cosine"})

# --- ingest (chunks from previous chapter) ---
docs = [
    "Medical leave is 12 days per year. Beyond that needs manager approval.",
    "HR documentation within 3 days of return is required.",
    "Install VPN, login with SSO, connect to internal network.",
]
ids = ["d1-c0", "d1-c1", "d2-c0"]
metas = [{"doc": "leave-policy", "seq": 0}, {"doc": "leave-policy", "seq": 1},
         {"doc": "vpn-guide", "seq": 0}]
col.add(documents=docs, ids=ids, metadatas=metas)   # default embedding fn auto

# --- retrieve ---
res = col.query(query_texts=["kitne din medical leave milta hai?"],
                n_results=2, where={"doc": "leave-policy"})   # metadata filter!
print("ids:", res["ids"][0])
print("distances:", [round(d, 3) for d in res["distances"][0]])
print("context assembly:")
for doc_id, doc in zip(res["ids"][0], res["documents"][0]):
    print(f"[{doc_id}] {doc}")
```

## 9. Line-by-line explanation

- `get_or_create_collection` — idempotent ingestion; `hnsw:space: cosine` — metric
  explicit (mismatch bug se bachav).
- `col.add(documents=...)` — Chroma ka default embedding function chunks ko auto embed
  karta hai (prototyping convenience); production me apna embedding model explicit use
  karo (query/index consistency).
- `where={"doc": "leave-policy"}` — server-side metadata filtering (tenant isolation ka
  base).
- `res["distances"]` — cosine distance (lower = closer); citations me score expose karne
  ke liye preserve.

## 10. Execution aur 11. Expected output

```text
ids: ['d1-c0', 'd1-c1']
distances: [0.71, 0.94]
context assembly:
[d1-c0] Medical leave is 12 days per year. Beyond that needs manager approval.
[d1-c1] HR documentation within 3 days of return is required.
```

Query leave-policy chunks retrieve hui (VPN chunk filter se excluded) — distances bhi
logical (c0 closest).

## 12. Practical application

- Project 03 — Chroma retriever + parent-child assembly.
- Project 04 — pgvector + hybrid + reranking (isi retriever ka production version).
- Retrieval latency budget: p95 tracking ([observability](../production-ai/reliability-observability.md)).

## 13. Common mistakes

- **Query/index embedding model mismatch** — silent garbage retrieval; config me ek hi
  model reference.
- **Filters client-side lagna** — post-filter recall loss; server-side `where`.
- **Document order ignore** — fragmented context; `(doc_id, seq_no)` sort.
- **k bada bina budget check** — context overflow (silent truncation) ya cost spike.
- **Chroma ephemeral client prod me** — persistence explicitly choose karo
  (`PersistentClient` path).

## 14. Performance aur security

- **Performance:** embed cache; ANN params (ef_search) tune; batch ingestion; rerank
  optional-k (retrieve 20 → rerank → top 5).
- **Security:** tenant filter mandatory server-side; embedding PII policy; store access
  control ([security](../production-ai/ai-security.md)).

## 15. Exercises

1. Chroma demo me `where` filter hata kar dekho — VPN chunk bhi aa jaata hai? Score
   compare karo.
2. `assemble_context` implement karo (upar spec se) + token budget test.
3. Local sentence-transformers se same chunks embed karke Chroma me daalo (custom
   embedding fn) — retrieval compare karo default ke saath.
4. Query cache design likho: question-normalised key → results TTL 10 min.

**Answers:** 1 — distances dekh kar relevant/irrelevant ka gap dekho (filter ka value
quantify). 3 — MiniLM vs default embedding quality difference golden set pe measure.

## 16. Interview Questions

**Q1. Embedding model selection process?**
*Answer:* Golden set pe candidates evaluate (precision/recall/MRR), language/domain fit,
dimension/latency/cost tradeoff, licence/self-host option. Model change = full re-embed
migration plan. Yaad rakho public MTEB leaderboards domain jargon (legal/code/Hinglish) par misrank kar sakte hain, isliye apne 50+ golden queries par eval run karna decisive hai.

**Q2. Context assembly ke engineering rules?**
*Answer:* Document-order sorting, token budget guard, dedupe overlap artifacts, citation
IDs preserve, aur prompt me clear delimiters. Quality > volume. Overlapping sibling chunks ko merge/dedupe karne aur top retrieved chunks ko edges par rakhne se lost-in-the-middle degradation kam hota hai.

**Q3. Retrieval latency ko optimize kaise karoge?**
*Answer:* Measure per-stage (embed/search/rerank). Optimise: query embedding cache,
ANN index params, batch ops, rerank sirf shortlist pe, streaming generation for
perceived latency. Embedding API calls aksar biggest slice (`50–150ms`) leti hain, isliye normalized query cache aur local fast bi-encoders immediate p95 win dete hain.

**Q4. Chroma vs pgvector decision?**
*Answer:* Prototype/solo → Chroma (zero infra). Production with Postgres + complex
metadata/joins/transactions → pgvector (one DB, SQL filters, backups). Scale/GPU ANN →
FAISS/managed services. Dual-DB sync bugs avoid karne ke liye agar app pehle se PostgreSQL par hai toh `pgvector` HNSW SQL transactions + ACL joins ek saath clean rakhta hai.

## 17. Quick Revision

- Same embedding model for index + query — non-negotiable.
- Server-side filters; document-order assembly; budget guard.
- Chroma prototype, pgvector production, FAISS scale/speed.
- Latency decomposition: embed + search + rerank + LLM — har stage measurable.

<div class="atlas-quiz" data-title="Quick Quiz — Embeddings & Vector Stores">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "L2-normalized embeddings par cosine similarity compute karna kis mathematical operation ke barabar hota hai?",
      "options": [
        "Cross product",
        "Dot product (inner product)",
        "Matrix inverse",
        "Determinant"
      ],
      "answer": 1,
      "explain": "Jab dono vectors ki L2 norm 1 ho jaati hai, tab `cos(theta) = dot(a, b) / (1 * 1) = dot(a, b)` — isliye inner product fast ho jaata hai."
    },
    {
      "q": "Hybrid retrieval (Dense vector search + Sparse BM25) pure dense search se aksar behtar kyun perform karta hai?",
      "options": [
        "Dense semantic meaning pakadta hai aur BM25 exact keywords, IDs, aur error codes miss nahi hone deta",
        "Hybrid search me chunking ki zaroorat nahi hoti",
        "BM25 GPU memory free karta hai",
        "Dense vectors sirf numbers store karte hain, text nahi"
      ],
      "answer": 0,
      "explain": "Dense search synonyms/paraphrases samajhta hai, jabki BM25 exact model numbers, acronyms, aur proper nouns par strong recall deta hai."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [Advanced Retrieval](advanced-retrieval.md) — hybrid + rerank
- [Evaluation & Production](evaluation-production.md)
- [Vector Databases](../databases/vector-databases.md) — storage deep dive

## 19. References

- Chroma docs — [docs.trychroma.com](https://docs.trychroma.com/) (verified 2026-12-18)
- sentence-transformers — [sbert.net](https://sbert.net/) (verified 2026-12-18)
- pgvector — [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector) (verified 2026-12-18)
- MTEB benchmark — [github.com/embeddings-benchmark/mteb](https://github.com/embeddings-benchmark/mteb) (verified 2026-12-18)
