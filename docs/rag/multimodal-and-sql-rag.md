---
title: Multimodal & Text-to-SQL RAG
description: Combining table/image extraction with VLM captioning and safe read-only Text-to-SQL retrieval with schema pruning.
tags: [rag, sql, multimodal]
status: evergreen
difficulty: intermediate
---

# 📊 Multimodal & Text-to-SQL RAG

## 1. Problem Pehle
Har enterprise knowledge plain paragraphs me nahi hoti — 40% data **tables, charts, PDFs**, aur **SQL databases** me hota hai (`"Pichle mahine ka total spend kitna tha?"` vector search se nahi, SQL aggregation se answer hota hai!).

## 2. Two Specialized RAG Paths
1. **Multimodal Document RAG:**
   - Tables ko Markdown/HTML preserve karo (plain text flatten karne se columns toot jaate hain).
   - Charts/diagrams ko VLM se structured summary + searchable text caption me convert karke index karo.
2. **Text-to-SQL RAG:**
   - Schema RAG (sirf relevant 3–5 table DDLs retrieve karo, 200 tables mat bhejo).
   - Generate `SELECT` query → **`validate_readonly_sql()`** (block `DROP/INSERT/DELETE/;`, enforce `LIMIT`) → execute on read-only DB user → explain result!

```mermaid
flowchart LR
    Q["User Question"] --> Router{"Narrative Docs vs\nMetrics / Aggregation?"}
    Router -->|"Docs / Charts"| Vec["Hybrid RAG + Table/Chart Summaries"]
    Router -->|"Exact Counts / Sums"| SQL["Schema Retrieve -> Generate SELECT -> Read-Only Guard -> DB"]
```

## 3. Hands-on Code (Read-Only Text-to-SQL Safety Guard)

```python
import re

FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|pragma)\b", re.I)

def safe_sql(sql: str) -> str:
    clean = sql.strip().rstrip(";").strip()
    if ";" in clean or not clean.lower().startswith(("select ", "with ")) or FORBIDDEN.search(clean):
        raise ValueError("Unsafe SQL blocked by read-only guard")
    if " limit " not in clean.lower():
        clean += " LIMIT 50"
    return clean

if __name__ == "__main__":
    print(safe_sql("SELECT model, COUNT(*) FROM runs GROUP BY model"))
```

## 4. Interview Q&A

**Q1. Text-to-SQL system me prompt injection / destructive query se kaise bachte ho?**
*Answer:* Layered defense: (1) DB connection strictly read-only role (`SELECT` only), (2) AST/regex single-statement `SELECT`/`WITH` validator + forced `LIMIT`, (3) tenant `WHERE` filter enforced server-side. Schema RAG me bhi sirf non-PII allowlisted views/tables expose karo taaki SQL injection ke bina bhi valid `SELECT` sensitive columns leak na kare.

## 5. Interactive Quiz

<div class="atlas-quiz" data-title="Multimodal & Text-to-SQL Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "'Last quarter me kitne users signup hue?' — is question ke liye vector RAG ke bajaye Text-to-SQL kyun chahiye?",
        "options": ["Exact counts/aggregations SQL queries compute karti hain, chunk similarity nahi", "SQL embeddings free hoti hain", "Vector DB numbers store nahi kar sakti"],
        "answer": 0,
        "explain": "Top-k chunk similarity cannot accurately aggregate across thousands of transactional rows."
      }
    ]
  }
  </script>
</div>

**Related:** [SQL Essentials](../databases/sql-essentials.md) · [Multimodal & Routing](../generative-ai/multimodal-and-routing.md) · [Project 07 MCP Server](../projects/07-mcp-server.md)
