---
title: History & Contributors
description: Why AI Engineering Atlas was built, architectural design decisions, milestones, and how to contribute cleanly.
date: 2026-12-15
tags:
  - garden
  - contributing
---

# 🏛️ History, Design Philosophy & Contributors

## Why AI Engineering Atlas Exists

Bahut saare learners aur working Python/backend developers jab **AI Engineering** me transition karne ki koshish karte hain, unhe teen frustrations face karni padti hain:

1. **Fragmented Hype:** YouTube par 20-minute "Build ChatGPT Clone in 5 Lines" videos milte hain jo retries, chunk overlap, database indexes, authentication, ya latency budgets bilkul skip kar dete hain.
2. **Stale Framework Tutorials:** Har 3 mahine me LangChain, LangGraph, ya MCP ke APIs badalte hain — bina version pinning ke beginners purane broken snippets debug karne me weeks waste kar dete hain.
3. **Language Barrier vs Depth:** Genuine system-design aur internals explanation aksar rigid academic prose me milti hai. Natural **Hinglish** me *first principles* samjhana — jahan technical terms exact English rahein aur intuition conversational professor jaisi ho — learning curve aadha kar deta hai.

Isi problem ko solve karne ke liye **AI Engineering Atlas** create kiya gaya: ek completely free, open-source, static GitHub Pages engineering textbook jisme **theory + math + runnable projects + tests + interview prep** sab ek hi verified repository me rahein.

## Key Architectural Decisions

- **Static-First Delivery:** Poori book MkDocs Material se compile hokar GitHub Pages par host hoti hai. Koi fake backend login ya analytics tracker nahi — reading progress, quizzes, aur SM-2 flashcards 100% browser `localStorage` me JSON export/import ke saath rehte hain.
- **No-Drift Code & Stats Discipline:** Part 18 ke code walkthroughs direct repository source files se `pymdownx.snippets` ke through pull hote hain, aur homepage/index metrics `scripts/generate_platform_data.py` build time par count karta hai.
- **Offline Mock + Optional Live NIM:** Har student ke paas day-1 GPU ya paid API key nahi hoti. Isliye sabhi 8 projects `ATLAS_MOCK=1` deterministic mode me test aur run hote hain, aur `NVIDIA_API_KEY` set karne par live `integrate.api.nvidia.com/v1` calls execute karte hain.

## Project Timeline

- **v1.0 (Initial Launch):** Core 73-chapter Hinglish syllabus, 51 SQLite-verified SQL queries, Projects 01–03.
- **v1.1 (8 Codebases & Blue Book UI):** Completed Projects 04–08, live NVIDIA NIM verification, Blue Book collapsible sidebar, 4 reading themes, Snowfall toggle, custom 404.
- **v2.0 (Learning Platform):** Digital Garden, Knowledge Graph, Cheatsheets Hub, Spaced-Repetition Flashcards, Parts 20–23 (`Local LLMs`, `Fine-Tuning`, `Evals`, `AI Frontends`), Start Here Wizard.
- **v2.1 (Quality & Trust Hardening):** Deepened Project walkthroughs (`>= 1,200` words), >=80% `pytest-cov` gates, 14 executable Colab notebooks, 256 YAML glossary terms + tooltips, 637 deep flashcards, PNG social cards, and automated CI integrity checks.

## How to Contribute

1. Read [Hinglish Style Guide](../contributing/style-guide.md) and root `CONTRIBUTING.md`.
2. Bug, broken link, ya outdated SDK notice mile? [Bug Report](https://github.com/23f2003236/AI-Engineering/issues/new?template=bug_report.md) open karo.
3. Naya TIL ya chapter improvement PR bhejne se pehle `mkdocs build --strict` aur `pytest` pass zaroor verify karo.
