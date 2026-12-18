---
title: Regex & Text Processing
description: Regular expressions, Unicode cleanup, PII masking, and citation extraction for AI and RAG pipelines.
tags: [foundations, python, rag]
status: evergreen
difficulty: beginner
---

# 🔤 Regex & Text Processing — Citations, Logs aur PII Cleaning

## 1. Problem Pehle
AI Engineering me 80% kaam messy text ke saath hota hai: PDFs se toote spaces, LLM outputs me `[1][2]` citations parse karna, logs se request IDs nikalna, aur user queries se email/phone/API keys mask karna. Regex (`re`) aur Unicode normalization bina heavy NLP libraries ke yeh kaam microseconds me karte hain.

## 2. Core Concept & Internals
Regex ek compact state-machine pattern hai jo text scan karta hai:
- `\d` digits, `\w` alphanumeric+underscore, `\s` whitespace
- `+` (1+), `*` (0+), `?` (optional/lazy), `{m,n}` count
- `(...)` capture group, `(?:...)` non-capturing group, `\b` word boundary
- **Critical Python rule:** hamesha raw strings `r"..."` use karo aur repeated hot-path patterns ko `re.compile(...)` karo!

```mermaid
flowchart LR
    Raw["Messy PDF / Chat Text"] --> Norm["Unicode NFKC + Whitespace Collapse"]
    Norm --> PII["PII & Secret Regex Redact"]
    PII --> Cite["Citation [1] Extractor"]
```

## 3. Hands-on Code (Runnable)

```python
import re
import unicodedata

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
KEY_RE = re.compile(r"\bnvapi-[A-Za-z0-9_-]{8,}\b")
CITE_RE = re.compile(r"\[(\d+)\]")

def clean_and_redact(text: str) -> dict:
    norm = " ".join(unicodedata.normalize("NFKC", text).split())
    masked = KEY_RE.sub("[REDACTED_KEY]", EMAIL_RE.sub("[REDACTED_EMAIL]", norm))
    citations = [int(n) for n in CITE_RE.findall(masked)]
    return {"text": masked, "citations": sorted(set(citations))}

if __name__ == "__main__":
    sample = "Contact   rohan@example.com or use nvapi-demo12345678. Ref [2] and [1]."
    print(clean_and_redact(sample))
```

=== "Windows PowerShell"
    ```powershell
    python regex_demo.py
    ```

=== "Linux / Bash"
    ```bash
    python3 regex_demo.py
    ```

## 4. Production Notes & Common Mistakes
- **Catastrophic backtracking (ReDoS):** Nested quantifiers jaise `(a+)+` untrusted user input par CPU freeze kar sakte hain — simple character classes aur bounded patterns rakho.
- **Greedy vs Lazy:** `.*?` use karo jab HTML/tag ke andar sabse pehla closing bracket pakadna ho.

## 5. Interview Q&A

**Q1. Python me `re.match` aur `re.search` me kya difference hai?**
*Answer:* `re.match` sirf string ke start (index 0) par check karta hai; `re.search` poori string me pehla match dhoondhta hai. Aksar beginners `re.match` ko substring search samajh kar false negatives laate hain; clear intent ke liye anchored `^` ke saath `re.search` zyada readable hota hai.

**Q2. ReDoS (Regular Expression Denial of Service) kya hota hai aur kaise bachte hain?**
*Answer:* Evil/nested quantifiers `(a+)+` par backtracking exponential time leti hai. Avoid nested quantifiers, cap input length before regex, ya linear-time `re2` use karo. Untrusted user prompts par slow catastrophic regex poora FastAPI asyncio event loop freeze kar sakti hai, isliye short timeouts aur linear patterns non-negotiable hain.

## 6. Interactive Quiz

<div class="atlas-quiz" data-title="Regex & Text Check">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Hot loop me regex fast aur clean rakhne ke liye kya karna chahiye?",
        "options": ["Module level par re.compile() use karna", "Har loop iteration me string concat karna", "Nested (.*)+ quantifiers lagana"],
        "answer": 0,
        "explain": "re.compile() regex state machine ko ek baar compile karta hai aur readability bhi badhata hai."
      }
    ]
  }
  </script>
</div>

**Related:** [Terminal Basics](terminal-basics.md) · [Ingestion & Chunking](../rag/ingestion-chunking.md) · [AI Security](../production-ai/ai-security.md)
