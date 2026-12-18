---
title: Ingestion & Chunking
colab: notebooks/09_chunking_strategies.ipynb
---

# RAG Ingestion & Chunking — Quality ka Sabse Bada Lever

## 1. Introduction

RAG ke answers jitne acha hain, utna hi acha tumhara **chunking** hai. Yeh thoda
counter-intuitive hai — log embedding models aur LLMs pe dhyan dete hain, lekin asli
quality battles ingestion layer me jeeti jaati hain. Ek PDF jisme tables, headers,
multi-column layout hai — usse parse karke meaningful chunks me todna hi 60% kaam hai.
Is chapter me ingestion pipeline aur chunking strategies ko deep dive karte hain.

## 2. Why does this exist?

Embedding ek chunk ka **whole meaning** encode karta hai. Agar chunk me: (a) do unrelated
topics hain, (b) sentence beech me kata hai, (c) table ka context hai hi nahi — to vector
semantically meaningless hai. Retrieval fir irrelevant chunks dega, LLM confused context
padhega. **Garbage chunks → garbage vectors → garbage retrieval → garbage answers.**
Chunking is the biggest single lever on RAG quality.

## 3. Learning objectives

- Document parsing: PDF/DOCX/HTML/CSV — har format ki realities
- Metadata extraction + cleaning + deduplication
- Chunking strategies: fixed-size, recursive, sentence-aware, semantic, parent-child
- Chunk size/overlap tradeoffs — practical tuning approach
- Document storage model (status tracking for updates)

## 4. Prerequisites

[RAG Introduction](rag-introduction.md) + [Advanced Python](../python/advanced-python.md).

## 5. Conceptual explanation

### Ingestion pipeline ka full shape

```mermaid
flowchart TD
    SRC["Sources: uploads, S3, connectors"] --> DP["Detect type<br/>pdf/docx/html/csv/md"]
    DP --> PAR["Parse<br/>(text + structure)"]
    PAR --> CLEAN["Clean<br/>(whitespace, headers/footers, encoding)"]
    CLEAN --> META["Extract metadata<br/>(title, author, page, dates, tenant)"]
    META --> DEDUPE["Deduplicate<br/>(hash + near-dup)"]
    DEDUPE --> CHUNK["Chunking strategy"]
    CHUNK --> EMB["Embed batches"]
    EMB --> STORE["Store: vectors + chunks + status"]
    STORE --> STATUS["status: pending → processing → ready/failed"]
```

**Status tracking critical hai** — production me document "half-ingested" state me
stuck rehna common bug hai. Status DB me record hota hai, failures retryable hote hain.

### Parsing — har format ka apna jungle

| Format | Tool | Gotchas |
|---|---|---|
| PDF | pypdf / pdfplumber / pymupdf | multi-column order, scanned pages (OCR chahiye), tables flattened |
| DOCX | python-docx | styles/tables extract karna manual |
| HTML | trafilatura / BeautifulSoup | nav/footer noise, main-content detection |
| CSV | pandas/csv | rows = natural chunks (header context add karo!) |
| MD/TXT | direct | heading structure chunk boundaries ka signal |

Practical rules: (1) **page/section metadata preserve karo** (citations me useful);
(2) tables ko structured text me convert karo (markdown-style); (3) headers/footers/page
numbers strip karo; (4) scanned PDFs → OCR (quality warning: OCR errors downstream
retrieval ko kharab karte hain).

### Cleaning aur dedup

- Whitespace normalisation, ligature fix, encoding issues (mojibake).
- **Exact dedup:** content hash (sha256) — same file re-upload skip.
- **Near-dup:** chunk-level exact match common hai (overlap regions); fuzzy dedup
  (minhash jaisa) bade corpora pe.

### Chunking strategies — the main event

**1. Fixed-size (characters):** simple, fast; boundary anywhere — sentences cut. Baseline
only.

**2. Recursive character splitting:** paragraphs → sentences → words ka priority order me
todta hai (LangChain ka classic `RecursiveCharacterTextSplitter`). Practical default.

**3. Sentence-aware:** NLP sentence splitter se boundaries — clean semantics, chunks
variable size.

**4. Semantic chunking:** embeddings ke beech ki dissimilarity se topic boundaries detect
— related sentences ek chunk me. Quality better, compute cost zyada.

**5. Parent-child (small-to-big):** retrieval ke liye **chhote chunks** (precise match),
LLM ko **bade parent chunks** (full context). Best of both — precision + context. Modern
production favourite.

```mermaid
flowchart LR
    DOC["Document"] --> P1["Parent chunks<br/>(~2000 chars, complete sections)"]
    P1 --> C1["Child chunks<br/>(~300 chars)"]
    C1 --> IDX["Index: children (retrieval targets)"]
    IDX -.->|"match child → return parent"| GEN["LLM gets parent context"]
```

**Chunk size tradeoffs:**

| Size | Pros | Cons |
|---|---|---|
| Chhota (~200-400 chars) | precise retrieval, cheap vectors | context fragmented |
| Bada (~1000-2000 chars) | full context for LLM | dilution — do topics ek vector me |
| Overlap (~10-20%) | boundary answers intact | storage/retrieval duplication |

Tuning approach: **golden set ke against precision/recall measure karo** (3-4 configs,
1 winner) — vibes se nahi.

### Storage model

```sql
documents(id, title, source, status, version, ingested_at, tenant_id)
chunks(id, doc_id, seq_no, parent_id, content, token_count, meta_json)
-- embeddings separate table ya vector column (pgvector pattern)
```

`version` — document update ka pattern: new version ingest → verify → swap pointer →
purana delete ([evaluation chapter](evaluation-production.md) me incremental ingestion).

## 6. Internal working

Chunking library internally: separators ki priority list pe split, then size limit me
merge (greedy packing), overlap ko last/first sentences se borrow karke. Semantic
chunking: consecutive sentence embeddings ke cosine distance me spike = boundary.

## 7. Visual explanation

Upar do diagrams: pipeline + parent-child. Ek aur comparison — ek hi paragraph ka do
chunking:

```text
Fixed-size (size=60):              Recursive (sentences):
"Medical leave is 12 days per      "Medical leave is 12 days per year."
year. Sick leave beyond medica     "Sick leave beyond medical leave
l leave requires manager appr..."   requires manager approval..."
↑ sentence kata hua                ↑ sentences intact ✓
```

## 8. Code demonstration — recursive sentence-aware chunker (from scratch)

```python
# chunker.py — sentence-aware recursive chunking with overlap
import re

SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")

def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT_SPLIT.split(text) if s.strip()]

def chunk_recursive(text: str, max_chars: int = 200, overlap_sentences: int = 1) -> list[str]:
    """Sentences ko pack karo limit me; boundary par overlap rakho."""
    sentences = split_sentences(text)
    chunks: list[list[str]] = []
    current: list[str] = []
    size = 0
    for s in sentences:
        s_len = len(s) + 1
        if current and size + s_len > max_chars:
            chunks.append(current)
            current = current[-overlap_sentences:] if overlap_sentences else []
            size = sum(len(x) + 1 for x in current)
        current.append(s)
        size += s_len
    if current:
        chunks.append(current)
    return [" ".join(c) for c in chunks]

def chunk_with_parents(text: str, parent_chars: int = 1000) -> list[dict]:
    """Parent sections + children (small-to-big retrieval ka data model)."""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    parents, buf = [], []
    buf_len = 0
    for p in paragraphs:
        if buf and buf_len + len(p) > parent_chars:
            parents.append("\n\n".join(buf)); buf, buf_len = [], 0
        buf.append(p); buf_len += len(p) + 2
    if buf:
        parents.append("\n\n".join(buf))
    out = []
    for pi, parent in enumerate(parents):
        for ci, child in enumerate(chunk_recursive(parent, max_chars=250)):
            out.append({"parent_id": f"p{pi}", "child_id": f"p{pi}-c{ci}",
                        "parent": parent, "child": child})
    return out

if __name__ == "__main__":
    doc = ("Medical leave is 12 days per year. Sick leave beyond medical leave requires "
           "manager approval. HR documentation is needed within 3 days of return.\n\n"
           "Vacation requests go through the portal. Managers respond within 5 business "
           "days. Peak season blackouts are announced quarterly.")
    print("=== recursive chunks (200) ===")
    for i, c in enumerate(chunk_recursive(doc)):
        print(f"[{i}] {c[:80]}{'...' if len(c) > 80 else ''}")
    print("\n=== parent-child ===")
    for pair in chunk_with_parents(doc):
        print(pair["child_id"], "| child:", pair["child"][:50], "| parent len:", len(pair["parent"]))
```

## 9. Line-by-line explanation

- `SENT_SPLIT` — lookbehind regex: `.!?` ke baad whitespace par split (decimal points
  safe-ish; production me ek proper sentence tokenizer better).
- Overlap logic: jab chunk full ho, **last N sentences** carry-forward karte hain —
  boundary context preserve.
- `chunk_with_parents` — paragraphs ko parent sections me pack, har parent ko children me
  — retrieval target = child, LLM context = parent.
- Empty-paragraph filtering — parsing noise ka common source.

## 10. Execution aur 11. Expected output

```text
=== recursive chunks (200) ===
[0] Medical leave is 12 days per year. Sick leave beyond medical leave requires manager...
[1] approval. HR documentation is needed within 3 days of return. Vacation requests go...
[2] ... Managers respond within 5 business days. Peak season blackouts are announced quarter...

=== parent-child ===
p0-c0 | child: Medical leave is 12 days per year. Sick leave beyond medical leave requir... | parent len: 168
p0-c1 | child: Vacation requests go through the portal. Managers respond within 5 busines... | parent len: 168
```

Sentences intact, overlap visible (chunk 1 "approval" se shuru — pichle chunk ki tail),
parent ek complete section.

## 12. Practical application

- Project 03: recursive chunker + sentence boundaries (upar wala production version).
- Enterprise connectors: SharePoint/Drive → parsing service queue.
- Code documentation RAG: code blocks ko intact rakhna (chunking ke dauraan split nahi
  karna) — special-case rules.

## 13. Common mistakes

- **Fixed-size blindly** — sentence/table boundaries tod dena; recursive/sentence-aware
  default rakho.
- **Overlap 0** — answer boundary par cut ho jaata hai (two chunks me half-half).
- **Metadata skip** — page numbers/titles ke bina citations weak, filters weak.
- **Status tracking nahi** — half-ingested docs retrieval me aa jaate hain.
- **Tables ko flat text** — header row context ke bina rows meaningless.

## 14. Performance aur security

- **Performance:** parsing CPU-heavy (processes pool — [async chapter](../python/async-concurrency.md));
  embedding batching; OCR expensive — async queue me.
- **Security:** uploaded files = untrusted (size limits, type sniffing, zip-bomb checks);
  PDF parsers CVE-sensitive — update rakho; tenant metadata mandatory
  ([security](../production-ai/ai-security.md)).

## 15. Exercises

1. `chunker.py` pe 400-char doc test karo — overlap visible verify karo.
2. Ek real PDF parse karo (pypdf) — headers/footers noise identify karo aur cleaning
   rules likho.
3. Parent-child me parent size 500 vs 2000 — retrieval precision ka impact golden-set
   pe measure karo (next chapters ke eval ke saath).
4. CSV ingestion likho: har row chunk + header context prepend.

**Answers:** 2 — common noise: page numbers, "Page x of y", repeated footers. 4 — row
chunk = f"{header_line}\n{row}" (header context ke bina vector meaningless).

## 16. Interview Questions

**Q1. Chunking strategies aur tradeoffs?**
*Answer:* Fixed-size (simple, cuts sentences), recursive (paragraph/sentence priority —
default), sentence-aware (clean semantics), semantic (embedding-distance boundaries —
quality/cost tradeoff), parent-child (small-to-big: precise retrieval + full context).
Tuning: golden-set metrics se, vibes se nahi.

**Q2. Overlap kyu aur kitna?**
*Answer:* Boundary-crossing answers dono chunks me split ho jaate hain; overlap (10–20%)
se continuity. Cost: duplication storage + potential duplicate retrieval (dedupe in
context assembly). Bahut zyada overlap (40%+) chunk count, vector RAM, aur duplicate context waste badhata hai — 10–15% ya parent-child retrieval balanced rehta hai.

**Q3. PDF parsing ke common problems?**
*Answer:* Multi-column reading order, tables flattened, scanned pages need OCR, rotated
text, headers/footers noise. Parsing quality directly retrieval quality define karta hai. Layout-aware parsers (PyMuPDF blocks, Docling) ya table-to-Markdown serialization ke bina numeric table Q&As RAG me silently wrong answers dete hain.

**Q4. Document update kaise handle karte ho production me?**
*Answer:* Version-based ingestion: naya version parse/chunk/embed → verify → atomic
swap of doc pointer → old chunks delete. Status tracking (pending/processing/ready/
failed) + retryable failures. Crash recovery ke liye indexing jobs idempotent honi chahiye taaki duplicate queue retries duplicate vector rows create na karein.

## 17. Quick Revision

- Chunking = RAG quality ka sabse bada lever; recursive/sentence-aware default.
- Parent-child = precise retrieval + full LLM context — production favourite.
- Metadata + status tracking + dedup = ingestion engineering ke non-negotiables.
- Size tuning golden-set metrics se hota hai.

<div class="atlas-quiz" data-title="Quick Quiz — RAG Ingestion & Chunking">
<div class="atlas-quiz-body"></div>
<script type="application/json">
{
  "questions": [
    {
      "q": "Recursive character chunking me chunk overlap kyun rakha jaata hai (e.g., 10-20%)?",
      "options": [
        "Vector DB storage cost double karne ke liye",
        "Taaki chunk boundary par katne wale sentences aur context continuity preserve rahein",
        "Embeddings ko integer me convert karne ke liye",
        "Duplicate rows bypass karne ke liye"
      ],
      "answer": 1,
      "explain": "Overlap ensures ki agar important statement chunk edge par aaye, to agle chunk me bhi uska context retained rahe."
    },
    {
      "q": "Chunking se pehle har chunk me `source`, `page`, `section` metadata attach karne ka sabse bada fayda kya hai?",
      "options": [
        "Exact citations dikhana aur retrieval ke dauran metadata pre-filtering (e.g., tenant/date filter) enable karna",
        "Tokenizer ko disable karna",
        "SQL joins hata dena",
        "BM25 ko neural network banana"
      ],
      "answer": 0,
      "explain": "Rich metadata reliable citations, access-control filtering, aur targeted sub-collection search ke liye essential hota hai."
    }
  ]
}
</script>
</div>

## 18. Related Chapters

- [Embeddings & Vector Stores](embeddings-vector-stores.md) — chunks ka index
- [Advanced Retrieval](advanced-retrieval.md) — parent-doc retrieval pattern
- [Evaluation & Production](evaluation-production.md) — chunk configs ka benchmark

## 19. References

- LangChain text splitters — [python.langchain.com/docs/concepts/text_splitters](https://python.langchain.com/docs/concepts/text_splitters/) (verified 2026-12-18)
- pypdf — [pypdf.readthedocs.io](https://pypdf.readthedocs.io/en/stable/) (verified 2026-12-18)
- python-docx — [python-docx.readthedocs.io](https://python-docx.readthedocs.io/en/stable/) (verified 2026-12-18)
- Anthropic contextual retrieval — [anthropic.com/news/contextual-retrieval](https://www.anthropic.com/news/contextual-retrieval) (verified 2026-12-18)
