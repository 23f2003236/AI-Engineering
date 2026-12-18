# Repository Audit (`AUDIT.md`) — Baseline Before ATLAS v2 Upgrade

**Audit Date:** 2026-12-18  
**Site URL:** https://23f2003236.github.io/AI-Engineering/  
**Repo:** `23f2003236/AI-Engineering` (`main` @ `54f106d`)  
**Scope:** `mkdocs.yml`, `docs/` (77 Markdown pages, ~116,747 words), `overrides/`, `projects/` (01–08), `.github/workflows/deploy.yml`, and installed Python environment.

---

## 1. Executive Summary

- **Foundation Health:** `mkdocs build --strict` passes with **0 warnings / 0 errors**. Custom 404 (`overrides/404.html`), 3 custom SVGs, 52+ Mermaid diagrams, MathJax v3, 4-theme switcher (`Dark Black`, `Blue Book Slate`, `Midnight Emerald`, `Daylight Light`), and snowfall canvas work cleanly.
- **Projects Health:** **All 8 projects (`01`–`08`) exist as real runnable Python packages with `103/103` passing pytest suites** in offline mock mode (plus live NVIDIA NIM verification on Projects 02 and 08).
- **Primary Gaps Identified:**
  1. **Leftover Placeholder Bug:** `docs/index.md` line 42 links `SOURCE_REGISTER.md` using `YOUR_GITHUB_USERNAME/AI-Engineering-Atlas` instead of `23f2003236/AI-Engineering`.
  2. **Part 03 Data Science Toolkit Gap:** `pandas`, `matplotlib`, and `seaborn` are absent from Part 03 (`numpy` appears briefly in `linear-algebra-essentials.md`; `scikit-learn` appears in `ml-foundations.md` and `essential-algorithms.md`).
  3. **Single-Chapter Thin Parts:**
     - Part 10 (LangChain): 1 content page (`core-concepts.md`)
     - Part 11 (LangGraph): 1 content page (`graph-fundamentals.md`)
     - Part 12 (MCP): 1 content page (`mcp-fundamentals.md`)
     - Part 13 (Agentic AI): 1 content page (`agent-fundamentals.md`)
     - Part 15 (DevOps): 1 content page (`docker-cicd.md`)
     - Part 18 (Industry Projects): 0 sub-pages in nav (`projects/index.md` only)
     - Part 19 (Interview Prep): 1 content page (`ai-engineer-interview-guide.md`, 729 words)
  4. **Quiz Coverage Gap:** 19 chapters have embedded `.atlas-quiz` blocks; **36 non-index content pages** lack quizzes.
  5. **Missing Platform / Digital Garden Features:** No `tags`, no RSS feed, no git last-updated dates, no knowledge graph view, no centralized `glossary.md` + hover tooltips, no `cheatsheets/` printable hub, no `flashcards` spaced-repetition deck, no Start Here 3-track wizard, no `llms.txt` / `robots.txt`, no Colab notebooks (`notebooks/`), and no Parts 20–23 (Open-Source/Local LLMs, Fine-Tuning/LoRA, LLM Eval CI, AI Frontends).
  6. **Note on `TODO` Matches:** `grep` hits for `todo` in `sql-exercises.md`, `vector-databases.md`, `essential-algorithms.md`, and `ml-foundations.md` are the Romanized Hinglish verb **"तोड़ो"** (*"break/split"*), **not** English unfinished `TODO` placeholders.
  7. **Note on `social` Plugin:** `Pillow` and `cairosvg` are absent in `.venv` (requiring native Cairo libs in CI). Static OpenGraph / Twitter preview assets + `overrides/main.html` meta tags avoid fragile C-library build failures.

---

## 2. Full Page Inventory (77 Pages)

*Criteria:* `index` (section landing), `deep` (>= 1,200 words), `ok` (600–1,199 words), `stub` (< 600 words non-index). Note: **0 stubs** exist; gaps are **module breadth** and **platform interactivity**.

| Page | Words | Code Blocks | Mermaid | Quizzes | Interview Qs | Exercises | Rating |
|---|---:|---:|---:|---:|---:|---:|---|
| `agentic-ai/agent-fundamentals.md` | 1661 | 5 | 1 | 2 | 4 | 1 | deep |
| `agentic-ai/index.md` | 165 | 0 | 0 | 0 | 0 | 0 | index |
| `computer-science/computer-fundamentals.md` | 1661 | 9 | 1 | 0 | 3 | 1 | deep |
| `computer-science/git-github.md` | 1628 | 11 | 1 | 0 | 4 | 1 | deep |
| `computer-science/index.md` | 332 | 0 | 0 | 0 | 0 | 0 | index |
| `computer-science/networking-web.md` | 1961 | 11 | 1 | 2 | 4 | 1 | deep |
| `computer-science/terminal-basics.md` | 1499 | 10 | 0 | 0 | 3 | 1 | deep |
| `databases/dbms-fundamentals.md` | 1908 | 13 | 1 | 0 | 5 | 1 | deep |
| `databases/index.md` | 336 | 1 | 1 | 0 | 0 | 0 | index |
| `databases/sql-essentials.md` | 2168 | 29 | 1 | 2 | 5 | 1 | deep |
| `databases/sql-exercises.md` | 9904 | 70 | 0 | 0 | 10 | 1 | deep |
| `databases/vector-databases.md` | 1673 | 9 | 1 | 0 | 4 | 1 | deep |
| `deep-learning/index.md` | 275 | 1 | 1 | 0 | 0 | 0 | index |
| `deep-learning/llm-fundamentals.md` | 1774 | 5 | 1 | 0 | 5 | 1 | deep |
| `deep-learning/neural-networks.md` | 1708 | 7 | 1 | 0 | 4 | 1 | deep |
| `deep-learning/nlp-embeddings.md` | 1785 | 9 | 1 | 0 | 4 | 1 | deep |
| `deep-learning/transformers.md` | 2004 | 7 | 1 | 2 | 5 | 1 | deep |
| `devops/docker-cicd.md` | 1296 | 9 | 1 | 2 | 0 | 0 | deep |
| `devops/index.md` | 157 | 0 | 0 | 0 | 0 | 0 | index |
| `dsa/advanced-patterns.md` | 4576 | 14 | 0 | 0 | 0 | 0 | deep |
| `dsa/complexity-and-patterns.md` | 1231 | 4 | 0 | 2 | 3 | 0 | deep |
| `dsa/core-data-structures.md` | 1308 | 18 | 0 | 0 | 4 | 0 | deep |
| `dsa/index.md` | 241 | 0 | 0 | 0 | 0 | 0 | index |
| `dsa/practice-problems.md` | 1569 | 28 | 0 | 0 | 3 | 0 | deep |
| `fastapi/ai-apis-fastapi.md` | 1617 | 17 | 1 | 0 | 4 | 1 | deep |
| `fastapi/fastapi-advanced.md` | 1431 | 19 | 1 | 0 | 4 | 1 | deep |
| `fastapi/fastapi-foundations.md` | 1498 | 11 | 1 | 2 | 4 | 1 | deep |
| `fastapi/index.md` | 241 | 0 | 0 | 0 | 0 | 0 | index |
| `generative-ai/index.md` | 240 | 1 | 1 | 0 | 0 | 0 | index |
| `generative-ai/llm-api-fundamentals.md` | 1566 | 11 | 1 | 0 | 4 | 1 | deep |
| `generative-ai/multimodal-and-routing.md` | 1134 | 5 | 1 | 2 | 2 | 0 | ok |
| `generative-ai/prompt-engineering.md` | 1740 | 13 | 1 | 0 | 4 | 1 | deep |
| `how-to-use-this-book.md` | 1725 | 0 | 0 | 0 | 3 | 1 | deep |
| `index.md` | 764 | 0 | 0 | 0 | 0 | 0 | index |
| `interview-preparation/ai-engineer-interview-guide.md` | 729 | 0 | 0 | 0 | 13 | 0 | ok |
| `interview-preparation/index.md` | 260 | 0 | 0 | 0 | 0 | 0 | index |
| `langchain/core-concepts.md` | 1200 | 15 | 1 | 2 | 0 | 0 | deep |
| `langchain/index.md` | 209 | 0 | 0 | 0 | 0 | 0 | index |
| `langgraph/graph-fundamentals.md` | 1499 | 13 | 1 | 2 | 4 | 1 | deep |
| `langgraph/index.md` | 139 | 0 | 0 | 0 | 0 | 0 | index |
| `machine-learning/essential-algorithms.md` | 1584 | 4 | 0 | 0 | 4 | 1 | deep |
| `machine-learning/index.md` | 178 | 0 | 0 | 0 | 0 | 0 | index |
| `machine-learning/ml-foundations.md` | 1702 | 10 | 0 | 2 | 4 | 1 | deep |
| `mathematics/calculus-optimization.md` | 1512 | 8 | 0 | 0 | 4 | 1 | deep |
| `mathematics/index.md` | 303 | 0 | 0 | 0 | 0 | 0 | index |
| `mathematics/linear-algebra-essentials.md` | 1647 | 9 | 1 | 2 | 4 | 1 | deep |
| `mathematics/probability-statistics.md` | 1516 | 7 | 1 | 0 | 4 | 1 | deep |
| `mcp/index.md` | 221 | 0 | 0 | 0 | 0 | 0 | index |
| `mcp/mcp-fundamentals.md` | 1647 | 7 | 1 | 2 | 4 | 1 | deep |
| `nvidia-nim/index.md` | 318 | 0 | 0 | 0 | 0 | 0 | index |
| `nvidia-nim/nvidia-chat-streaming-tools.md` | 1495 | 13 | 1 | 0 | 4 | 1 | deep |
| `nvidia-nim/nvidia-setup.md` | 1888 | 15 | 1 | 2 | 4 | 1 | deep |
| `production-ai/ai-security.md` | 1530 | 5 | 1 | 2 | 4 | 1 | deep |
| `production-ai/index.md` | 200 | 1 | 1 | 0 | 0 | 0 | index |
| `production-ai/reliability-observability.md` | 1395 | 6 | 2 | 0 | 4 | 1 | deep |
| `progress.md` | 663 | 0 | 0 | 1 | 0 | 0 | ok |
| `projects/index.md` | 456 | 0 | 0 | 0 | 0 | 0 | index |
| `python/advanced-python.md` | 1859 | 25 | 1 | 0 | 4 | 1 | deep |
| `python/async-concurrency.md` | 1963 | 15 | 1 | 2 | 4 | 1 | deep |
| `python/data-structures.md` | 1661 | 27 | 1 | 0 | 4 | 1 | deep |
| `python/index.md` | 319 | 0 | 0 | 0 | 0 | 0 | index |
| `python/oop.md` | 1743 | 19 | 1 | 0 | 4 | 1 | deep |
| `python/python-engineering.md` | 1771 | 23 | 1 | 0 | 4 | 1 | deep |
| `python/python-fundamentals.md` | 1760 | 29 | 1 | 0 | 4 | 1 | deep |
| `rag/advanced-retrieval.md` | 1856 | 7 | 1 | 2 | 4 | 1 | deep |
| `rag/embeddings-vector-stores.md` | 1377 | 11 | 1 | 0 | 4 | 1 | deep |
| `rag/evaluation-production.md` | 1371 | 7 | 1 | 0 | 4 | 1 | deep |
| `rag/index.md` | 297 | 1 | 1 | 0 | 0 | 0 | index |
| `rag/ingestion-chunking.md` | 1791 | 10 | 2 | 0 | 4 | 1 | deep |
| `rag/rag-introduction.md` | 2026 | 7 | 1 | 2 | 4 | 1 | deep |
| `roadmap.md` | 1038 | 2 | 2 | 0 | 2 | 1 | ok |
| `system-design/ai-system-designs-2.md` | 12934 | 54 | 4 | 0 | 0 | 0 | deep |
| `system-design/ai-system-designs-3.md` | 2338 | 14 | 6 | 0 | 0 | 0 | deep |
| `system-design/ai-system-designs.md` | 1210 | 14 | 2 | 0 | 0 | 0 | deep |
| `system-design/distributed-systems.md` | 978 | 5 | 1 | 0 | 4 | 0 | ok |
| `system-design/fundamentals.md` | 1140 | 3 | 1 | 2 | 3 | 0 | ok |
| `system-design/index.md` | 248 | 0 | 0 | 0 | 0 | 0 | index |

---

## 3. Industry Projects Status (`projects/01`–`08`)

All 8 projects exist as full Python packages with tests (`103/103` passing):
1. `projects/01-python-foundations` (`atlas_textkit`) — 19 passed
2. `projects/02-fastapi-nvidia-llm` (`app`) — 9 passed (+ live NVIDIA test verified)
3. `projects/03-document-rag` (`doc_rag`) — 51 passed
4. `projects/04-production-rag` (`prod_rag`) — 8 passed
5. `projects/05-langchain-application` (`atlas_langchain`) — 6 passed
6. `projects/06-langgraph-agent` (`atlas_langgraph`) — 4 passed
7. `projects/07-mcp-server` (`atlas_mcp`) — 3 passed
8. `projects/08-ai-engineering-capstone` (`atlas_capstone`) — 3 passed (+ live NVIDIA test verified)

*Gap:* Part 18 (`docs/projects/`) lacks per-project walkthrough pages in the website nav.

---

## 4. Prioritized Upgrade Backlog (Mapped to Phases 1–5)

1. **Phase 1 (Foundation & SEO):** Fix `docs/index.md` placeholder, add `docs/verified-sources.md`, governance templates (`CODE_OF_CONDUCT.md`, `.github/ISSUE_TEMPLATE/`, `CITATION.cff`, `docs/contributing/style-guide.md`), enable Material `tags`, `git-revision-date-localized`, `rss`, `redirects`, `minify`, add `overrides/main.html` SEO/OG/JSON-LD + per-page metadata strip, and build `scripts/generate_platform_data.py` (`graph.json`, `flashcards.json`, `llms.txt`, `llms-full.txt`, `robots.txt`).
2. **Phase 2 (Digital Garden & Learning Engine):** Create `docs/garden/*`, `docs/atlas-graph.md`, `docs/glossary.md`, `docs/cheatsheets/*` (10 one-pagers), `docs/flashcards.md`, `docs/tags.md`, and extend `extra.js`/`extra.css` with Start Here wizard, gamified progress (XP, streaks, badges, JSON export/import), reading time, backlinks, glossary tooltips, feedback widget, random chapter button, and keyboard shortcut modal (`?`).
3. **Phase 3 (Content Depth + Parts 20–23 + Colab Notebooks):** Expand Parts 01–17 thin areas, add 8 Part 18 project walkthrough pages, add Parts 20–23, create runnable `.ipynb` notebooks in `notebooks/`.
4. **Phase 4 (Career Hub):** Rebuild Part 19 with role map, 200+ interview Q&As feeding flashcards, STAR behavioral answers, resume/portfolio/LinkedIn templates, fresher 90-day India job plan, and interactive mock-interview timer.
5. **Phase 5 (Landing Page v2, Quiz Pass, CI & Browser QA):** Add quizzes to remaining non-index chapters, upgrade `docs/index.md`, add `.github/workflows/ci.yml` + `.pre-commit-config.yaml`, verify desktop (1440px) & mobile (390px) in live headless browser, produce Walkthrough artifact with screenshots, and push.
