---
title: Prompts & Evals Cheatsheet
tags: [cheatsheet, genai, evals]
---
# 🎯 Prompts, Structured Outputs & Evals Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

- **Prompt Stack:** `System (role + boundaries)` → `Developer rules` → `Retrieved/Untrusted Data (explicitly delimited)` → `User query`.
- **Structured Outputs:** Pydantic schema (`model.with_structured_output(Schema)`) + retry once on parse error.
- **Decoding:** `temperature=0.0` for extraction/JSON/RAG; `0.6–0.8` for creative brainstorming.
- **Evals Pyramid:**
  1. **Unit Deterministic (fast, free):** JSON schema validity, regex format, refusal on unanswerables, `hit@k`/`MRR`.
  2. **Golden Regression Gate (CI):** 30–100 curated edge-case items run on every prompt/model change.
  3. **LLM-as-Judge (nightly/PR):** Explicit 1–5 rubric + swap A/B positions in pairwise comparison to avoid position bias.
