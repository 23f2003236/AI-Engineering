---
title: Project 01 — Python Engineering Toolkit
tags: [projects, python, testing]
status: evergreen
difficulty: beginner
---

# 🛠️ Project 01 Walkthrough — `atlas_textkit` Python Toolkit

**Folder:** `projects/01-python-foundations/` · **Tests:** `19 passed`

## Architecture & File Tour

```mermaid
flowchart LR
    CLI["cli (__main__.py)"] --> Tok["tokens.py (estimate_tokens, trim_to_budget)"]
    CLI --> Chk["chunking.py (split_sentences, chunk_text)"]
    CLI --> Cit["citations.py (parse_citations, merge_citations)"]
```

- `src/atlas_textkit/chunking.py` — sentence-aware overlapping text splitter.
- `src/atlas_textkit/tokens.py` — heuristic token estimator + context budget trimmer.
- `src/atlas_textkit/citations.py` — regex `[n]` citation parser & formatter.
- `tests/` — 19 parameterized pytest unit tests covering boundaries and edge cases.

## Run Locally

=== "Windows PowerShell"
    ```powershell
    cd projects\01-python-foundations
    py -3 -m venv .venv; .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest -v
    ```

=== "Linux / Bash"
    ```bash
    cd projects/01-python-foundations
    python3 -m venv .venv && source .venv/bin/activate
    pip install -e ".[dev]"
    pytest -v
    ```

## Copyable Resume Bullet (Truthful Template)
- *Built `atlas_textkit`, a typed modular Python CLI and library for sentence-aware overlapping text chunking, token-budget trimming, and citation parsing with 19 parameterized `pytest` unit tests.*

## Interview Q&A
**Q1. Chunking me overlap kyun rakhte hain aur boundary split kaise handle karte ho?**
*Answer:* Overlap sentence boundaries par katne wale context ko preserve karta hai taaki adjacent chunks me shared anchors rahein; `split_sentences` whole sentences ke around break prefer karta hai.

**Related:** [Projects Catalog](index.md) · [Python Engineering](../python/python-engineering.md)
