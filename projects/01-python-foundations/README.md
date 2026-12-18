# Project 01 — Python Engineering Toolkit (`atlas_textkit`)

Reusable Python package jisme RAG/AI apps ke core text utilities hain: chunking, token
estimation, citation parsing. Purpose: **professional packaging + testing** ke patterns
practice karna ([Python Engineering chapter](../../docs/python/python-engineering.md)).

## Architecture

```text
src/atlas_textkit/
├── __init__.py      # public API
├── chunking.py      # sentence-aware chunking + overlap
├── tokens.py        # token estimation + context budgeting
└── citations.py     # [doc:chunk] citation parse/format/merge
```

## Quick start

=== "Windows PowerShell"

    ```powershell
    cd projects/01-python-foundations
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[dev]"
    pytest -v
    python -m atlas_textkit --help
    ```

=== "Linux / Bash"

    ```bash
    cd projects/01-python-foundations
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"
    pytest -v
    python -m atlas_textkit --help
    ```

## Sample run (CLI)

```bash
python -m atlas_textkit chunk --size 200 --overlap 1 "RAG retrieval karta hai. LLM answer deta hai. Context matters!"
```

Expected output:

```text
[0] RAG retrieval karta hai. LLM answer deta hai. Context matters!
1 chunk(s)
```

## Tests

- `tests/test_chunking.py` — boundary invariants (overlap crossing, sentence integrity,
  invalid params), parameterized sizes.
- `tests/test_tokens.py` — estimation bounds, budget trimming behavior.
- `tests/test_citations.py` — parse/format round-trip, dedupe merge.

**Test results (recorded 2026-12-18):** executed locally — `pytest -v` → all passed
(see PROJECT_STATUS.md at repo root for the recorded run output).

## Security notes

- Sirf stdlib use hota hai — zero dependency attack surface.
- CLI user input ko file path ke roop me use nahi karta (injection-safe design).

## Possible improvements

- Regex sentence splitter → NLP tokenizer (spacy/nltk) option.
- Tokenizer-accurate counting via tiktoken-style BPE (optional extra).
- Streaming iterator API for very large documents.
