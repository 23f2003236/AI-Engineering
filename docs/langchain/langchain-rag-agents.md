---
title: LangChain RAG & Agent Integration
description: Connecting vector retrievers as @tool functions inside create_agent with citation enforcement and error handling.
tags: [langchain, rag, agents]
status: evergreen
difficulty: intermediate
---

# 🔍 LangChain RAG Agents (`create_agent` + Retriever Tool)

## 1. Problem Pehle
Fixed RAG har query par retrieve karta hai — even `"Hi, thanks!"` par bhi! Jab retriever ko `@tool` ke roop me `create_agent` ko dete ho, to agent decide karta hai ki kab KB search karni hai aur multi-step follow-up search bhi kar sakta hai.

## 2. Architecture

```mermaid
flowchart LR
    Q["User Query"] --> Model["create_agent (ChatModel)"]
    Model -->|"needs facts"| Tool["@tool search_kb(query)"]
    Tool --> Index["Hybrid / Vector Index"]
    Index -->|"chunks [1][2]"| Model
    Model -->|"chitchat or done"| Ans["Cited Final Answer"]
```

## 3. Hands-on Code (Retriever as `@tool`)

```python
from langchain_core.tools import tool

DOCS = {"sla": "P1 gateway outage SLA is 4 hours.", "rrf": "RRF constant k=60."}

@tool
def search_kb(query: str) -> str:
    """Search internal engineering knowledge base for SLAs, RAG settings, and policies."""
    q = query.lower()
    hits = [f"[{k}] {v}" for k, v in DOCS.items() if k in q or any(w in v.lower() for w in q.split())]
    return "\n".join(hits) if hits else "No matching KB documents found."

print(search_kb.invoke({"query": "P1 SLA"}))
```

## 4. Interview Q&A

**Q1. Fixed RAG chain vs Agentic RAG tool me tradeoff kya hai?**
*Answer:* Fixed RAG single deterministic retrieval hop me fast aur sasta hai; Agentic RAG tool multi-hop/conditional retrieval me flexible hai par extra LLM decision latency add karta hai.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="LangChain RAG Agent Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Retriever ko `@tool` banane ka main advantage kya hai?",
        "options": ["Model zaroorat hone par hi search karta hai aur query refine karke dubara search kar sakta hai", "Embeddings free ho jaati hain", "Vector DB ki zaroorat khatam hoti hai"],
        "answer": 0,
        "explain": "Tool-based retrieval avoids unnecessary searches on greetings and supports iterative refinement."
      }
    ]
  }
  </script>
</div>

**Related:** [LangChain Core](core-concepts.md) · [GraphRAG & Agentic RAG](../rag/graphrag-and-agentic-rag.md) · [Project 05](../projects/05-langchain-app.md)
