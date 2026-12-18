---
title: Updates & Changelog
description: Dated release log mirroring CHANGELOG.md across AI Engineering Atlas v1.0, v1.1, and v2.x upgrades.
date: 2026-12-18
tags:
  - garden
  - changelog
---

# 📰 Updates & Changelog (Naya Kya Hai)

Is page par har major milestone aur verification log chronologically track hota hai (mirrors root `CHANGELOG.md`). Updates ke liye [RSS Feed](https://23f2003236.github.io/AI-Engineering/feed_rss_created.xml) subscribe karo.

## 2026-12-18 — v2.1 (ATLAS Defect Hardening, Quality & Trust Pass)
- **Measured Stats & Integrity:** `scripts/generate_platform_data.py` ab build time par live `stats.json` (pages, words, parts, quizzes, flashcards, notebooks, projects, collected tests, glossary terms, Q&As) generate karta hai taaki homepage stats bar aur Part 18 table kabhi drift na hon.
- **Social Cards & Self-Hosted Assets:** SVG preview card ko crisp 1200x630 PNG cards (`docs/assets/og-card.png` + per-Part PNGs) se replace kiya gaya aur MathJax/Mermaid self-hosted bundle rules harden kiye gaye.
- **Deep Walkthroughs & Deeper Tests (P0.3–P0.5):** Sabhi 8 Part 18 project walkthroughs ko `pymdownx.snippets` code includes, Mermaid diagrams, scaling/cost notes aur 5+ interview Q&As ke saath expand kiya; sabhi 8 project test suites ko >=80% `src/` coverage gates + `@pytest.mark.live` checks ke saath expand kiya; Part 19 Career Hub me 8 full STAR stories, 15 ML/AI System Design breakdowns, ATS `.docx` resume template, role matrix, 90-day plan, aur 125+ Q&As add kiye.
- **Notebooks, Flashcards & Glossary (P0.6, P1.2–P1.4):** Interactive Colab/Jupyter notebooks ko 14 executed notebooks (+ static HTML previews) tak badhaya; spaced-repetition flashcards ko deep 25+ word answers aur per-part balance ke saath 637 cards kiya; glossary ko `docs/data/glossary.yml` me 256 terms + site-wide hover tooltips ke saath rebuild kiya; Digital Garden me 10 runnable TILs, 32 reading sources, release notes aur 5 standalone technical postmortems add kiye.

## 2026-12-18 — v2.0 (Learning Platform + Digital Garden + Career Hub)
- Added `AUDIT.md` baseline audit, `CODE_OF_CONDUCT.md`, `CITATION.cff`, issue/PR templates, `.pre-commit-config.yaml`, aur `docs/contributing/style-guide.md`.
- Enabled `tags`, `git-revision-date-localized`, `rss`, `redirects`, aur `minify` plugins with `overrides/main.html` SEO/OpenGraph/JSON-LD aur `llms.txt` / `llms-full.txt` / `robots.txt`.
- Built Interactive Knowledge Graph (`atlas-graph.md`), Spaced-Repetition Flashcards (`flashcards.md`), 10 Printable Cheatsheets, Start Here 3-Track Wizard, Gamified Progress Dashboard (streaks, XP, badges, JSON export/import), aur Parts 20–23 (`Local LLMs`, `Fine-Tuning`, `Evals`, `AI Frontends`).

## 2026-12-18 — v1.1 (8 Industry Projects + Blue Book UI + Live Pages)
- Completed all 8 runnable projects (`01-python-foundations` through `08-ai-engineering-capstone`) with mock (`ATLAS_MOCK=1`) and live modes.
- Live-verified NVIDIA NIM (`integrate.api.nvidia.com/v1`) models (`nvidia/nemotron-3.5-bolt-e4b` chat + `nvidia/nemotron-3.5-embed-1b` embeddings).
- Implemented Blue Book collapsible sidebar, 4 reading themes (`Dark Black`, `Blue Book Slate`, `Midnight Emerald`, `Daylight Light`), ambient Snowfall toggle, custom `404.html`, and 3 architecture SVGs.

## 2026-12-18 — v1.0 (Initial Curriculum Launch)
- Published core Hinglish curriculum across Computer Science, Python, Math/ML, Databases & SQL (51 executed exercises), Deep Learning, GenAI, NVIDIA NIM, FastAPI, RAG, LangChain, LangGraph, MCP, Agents, Production LLMOps, DevOps, DSA, and System Design.
