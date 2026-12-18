---
title: Contextual Retrieval & Reranking Deep Dive
description: Prepending chunk context headers at ingestion, BM25 + dense RRF math, and cross-encoder vs LLM reranking tradeoffs.
tags: [rag, retrieval]
status: evergreen
difficulty: intermediate
---

# 🎯 Contextual Retrieval & Reranking Deep Dive

## 1. Problem Pehle
Chunking aksar pronoun aur title context tod deti hai: e.g. `"Revenue grew 14% in Q3 due to cloud adoption."` — kis company ka Q3? Agar chunk ke aage document context nahi hai to BM25 aur embeddings dono confuse ho jaate hain!

## 2. Contextual Retrieval Pattern
Ingestion time par har chunk ke upar chhota **situating header** prepend karo:
- **Zero-LLM fast baseline:** Document title + section heading path (`[Acme Q3 FY26 Report > Cloud Segment] ...`) prepend karna!
- **LLM Contextualization:** Chhote/fast LLM se 1-line context prefix generate karna jab headings inconsistent hon.

```mermaid
flowchart LR
    Chunk["Raw Chunk:\n'Revenue grew 14%...'"] --> Enrich["Prepend Context Header:\n'[Doc: Acme Q3 | Sec: Cloud]'"]
    Enrich --> Dual["Index in BOTH BM25 & Dense Store"]
    Dual --> Rerank["Shortlist Top-20 -> Rerank Top-4"]
```

## 3. Hands-on Code (Section-Aware Contextual Prefixing)

```python
def contextualize_chunks(doc_title: str, sections: list[tuple[str, str]]) -> list[str]:
    return [f"[Document: {doc_title} | Section: {sec_title}] {body.strip()}" for sec_title, body in sections]

if __name__ == "__main__":
    out = contextualize_chunks("Gateway Runbook", [("Circuit Breaker", "Opens after 5 consecutive 5xx errors.")])
    print(out[0])
```

## 4. Interview Q&A

**Q1. Contextual prefix ko embeddings ke saath BM25 index me bhi daalna kyun zaroori hai?**
*Answer:* Kyunki product/service naam (`Gateway`, `Acme`) aksar heading me hote hain body paragraph me nahi — prefix daalne se BM25 exact-term match bhi recover ho jaata hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Contextual Retrieval Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Chunk text ke upar `[Doc Title | Section Heading]` prepend karne ka zero-LLM benefit kya hai?",
        "options": ["Orphan pronouns aur missing entity names dense + BM25 dono me searchable ho jaate hain", "Vector dimension double ho jaati hai", "Chunk overlap ki zaroorat nahi rehti"],
        "answer": 0,
        "explain": "Structural breadcrumbs preserve document/section identity inside every isolated chunk."
      }
    ]
  }
  </script>
</div>

**Related:** [Ingestion & Chunking](ingestion-chunking.md) · [Advanced Retrieval](advanced-retrieval.md) · [Project 04 Production RAG](../projects/04-production-rag.md)
