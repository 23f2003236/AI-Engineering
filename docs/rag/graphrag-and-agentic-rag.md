---
title: GraphRAG & Agentic RAG
description: When flat chunk retrieval fails, using entity/relation knowledge graphs and iterative agentic retrieval loops.
tags: [rag, agents, langgraph]
status: evergreen
difficulty: advanced
---

# 🕸️ GraphRAG & Agentic RAG — Jab Flat Chunks Kaafi Na Hon

## 1. Problem Pehle
Agar user pooche *"Saare 2026 compliance docs me kaunse common security risks repeat hue hain?"* (global corpus synthesis) ya *"Project Alpha ke lead engineer ka backup manager kaun hai?"* (multi-hop across docs), to simple top-4 cosine chunks fail ho jaate hain! Yahan **GraphRAG** aur **Agentic RAG** kaam aate hain.

## 2. Two Complementary Upgrades
- **GraphRAG:** Ingestion ke dauran entities (`Person`, `Service`, `Policy`) aur relationships (`OWNS`, `DEPENDS_ON`) nikal kar Knowledge Graph + community summaries banate hain — multi-hop aur global summarization queries ke liye best.
- **Agentic RAG (CRAG / Self-RAG pattern):** Ek stateful retrieval loop jo pehle retrieve karta hai, relevance grade karta hai, agar context weak ho to **query rewrite** ya **fallback tool search** karta hai, tab generate karta hai!

```mermaid
flowchart LR
    Q["Complex / Multi-Hop Query"] --> Ret["Retrieve Chunks + Graph Neighbors"]
    Ret --> Grade{"Context Sufficient?"}
    Grade -->|"No (max 2 loops)"| Rewrite["Rewrite / Decompose Query"]
    Rewrite --> Ret
    Grade -->|"Yes"| Gen["Grounded Synthesis + Citations"]
```

## 3. Hands-on Code (Minimal Agentic Retrieve-Grade-Rewrite Loop)

```python
KB = {
    "svc-gateway": "Gateway service owner is Platform-Core; depends on Redis-Cluster.",
    "redis-cluster": "Redis-Cluster on-call lead is Priya Sharma (P1 SLA 15m).",
}

def agentic_lookup(entities: list[str]) -> list[str]:
    evidence, visited = [], set()
    queue = list(entities)
    while queue and len(visited) < 4:
        ent = queue.pop(0)
        if ent in visited:
            continue
        visited.add(ent)
        text = KB.get(ent.lower())
        if text:
            evidence.append(f"[{ent}] {text}")
            if "redis-cluster" in text.lower():
                queue.append("redis-cluster")
    return evidence

if __name__ == "__main__":
    print(agentic_lookup(["svc-gateway"]))
```

## 4. Interview Q&A

**Q1. Har RAG app ko GraphRAG par kyun nahi migrate karna chahiye?**
*Answer:* Graph extraction (LLM entity/edge extraction on every chunk) ingestion cost, latency, aur maintenance complexity 5–10× badha deta hai. Pehle Hybrid BM25+Dense+Rerank maximize karo; GraphRAG sirf multi-hop/global corpus questions par lagao.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="GraphRAG & Agentic RAG Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Global question 'Across all 500 incident reports, what are the top 3 recurring causes?' me standard top-k chunk RAG kyun fail hota hai?",
        "options": ["Top-4 chunks poore 500 docs ka global aggregate nahi dikha sakte", "Cosine similarity negative ho jaati hai", "BM25 strings crash ho jaati hain"],
        "answer": 0,
        "explain": "Top-k chunk retrieval local facts ke liye hai; global thematic queries ko hierarchical summaries ya GraphRAG communities chahiye."
      }
    ]
  }
  </script>
</div>

**Related:** [Advanced Retrieval](advanced-retrieval.md) · [LangGraph Fundamentals](../langgraph/graph-fundamentals.md) · [Evaluation & Production](evaluation-production.md)

## Flashcard Interview Q&As (Deep Review)

**Q2. Agentic RAG me multi-step query decomposition kab latency aur cost justify karti hai?**
*Answer:* Jab user comparative ya multi-hop sawal puche ('Project 04 vs 07 auth differences') jisme ek single vector search dono documents simultaneously na la paaye; simple factual lookups direct hybrid retrieval par faster aur cheaper rehte hain. `[tags: rag, agents]`

**Q3. Self-RAG / Corrective RAG (CRAG) grading loop hallucination kaise rokte hain?**
*Answer:* Generation se pehle lightweight grader retrieved chunks ko `relevant/ambiguous/irrelevant` score deta hai; irrelevant hone par query rewrite ya web/secondary index fallback trigger hota hai aur totally unsupported claims block hote hain. `[tags: rag, guardrails]`

**Q4. GraphRAG global corpus summaries ('What are top 5 recurring incident themes?') kaise solve karta hai?**
*Answer:* Standard top-K vector RAG poore corpus ke sirf 5 local snippets dekhta hai aur global themes miss karta hai; GraphRAG entity communities banakar hierarchical community summaries aggregate karta hai, though indexing cost significantly higher hoti hai. `[tags: rag, graphrag]`

**Q5. Knowledge Graph extraction + Vector RAG hybrid pipeline me graph stale hone ka risk kaise control karte hain?**
*Answer:* Document delete ya update hone par chunk-level provenance edge IDs track karni padti hain warna orphan graph entities deleted policy facts survive kar leti hain — transactional chunk-entity lineage store zaroori hai. `[tags: rag, architecture]`
