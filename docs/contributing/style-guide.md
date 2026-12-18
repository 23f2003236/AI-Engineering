---
title: Hinglish Style Guide
description: Writing standards, Hinglish tone conventions, and chapter structure for AI Engineering Atlas contributors.
tags:
  - contributing
---

# ✍️ Hinglish Writing & Chapter Style Guide

## 1. Core Tone
- **Senior Friend / Mentor Voice:** "Chalo pehle samajhte hain ki RAG ki zaroorat aakhir kyun padi."
- **Technical Terms Stay English:** Kabhi bhi `embedding`, `token`, `gradient`, `latency`, `endpoint`, `schema`, `thread` jaise technical words ko textbook Hindi me translate mat karo.
- **Spelling Consistency:**
  - Use `kyun`, `nahi`, `chahiye`, `samajhte`, `banate`, `dekho`, `karo` consistently.
  - Short paragraphs (2–4 lines max). Analogy first, formula/jargon second.
  - Max 1 emoji per heading; avoid emoji clutter inside body paragraphs.

## 2. Standard Chapter Blueprint
Har substantial chapter me yeh blocks hone chahiye:
1. Front-matter (`title`, `description`, `tags`, `status`, `difficulty`, optional `colab`).
2. **Problem First (`Why does this exist?`)** — real engineering pain point.
3. **Core Concept + Internals** — mental model + Mermaid/SVG diagram.
4. **Runnable Code** — deterministic offline/mock mode + Windows PowerShell & Linux Bash tabs.
5. **Production Notes + Common Mistakes** — errors, timeouts, cost, security.
6. **Interview Q&A** — `**Q1. ...**` followed by `*Answer:* ...` (auto-indexed into `/flashcards/`!).
7. **Interactive Quiz** — `<div class="atlas-quiz">` JSON block.
8. **Related Chapters & Verified References** — cross-link 3–5 chapters + cite `SOURCE_REGISTER.md`.
