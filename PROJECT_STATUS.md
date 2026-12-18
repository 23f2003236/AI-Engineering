# PROJECT STATUS

**Last updated:** 2026-12-18 (ATLAS v2.0 — Learning Platform, Digital Garden, Parts 20–23, Career Hub, 108 Quizzes, Chrome QA Verified)
**Live URL:** https://23f2003236.github.io/AI-Engineering/

## ✅ Completed work

### Phase 0–1 — Audit, Governance, Plugins & Platform Generator
- Audited full baseline in `AUDIT.md` (resolved `YOUR_GITHUB_USERNAME` placeholder, confirmed Hindi "तोड़ो" vs unfinished marker, expanded thin Parts, added Part 03 toolkit + Parts 20–23).
- Added community & governance files: `CODE_OF_CONDUCT.md`, `CITATION.cff`, `docs/contributing/style-guide.md`, `docs/verified-sources.md`, `docs/tags.md`, `.pre-commit-config.yaml`, `CHANGELOG.md`, GitHub issue/PR templates, and `.github/workflows/ci.yml`.
- Installed and pinned MkDocs plugins in `requirements.txt`: `mkdocs-rss-plugin==1.20.0`, `mkdocs-git-revision-date-localized-plugin==1.8.0`, `mkdocs-redirects==1.2.3`, `mkdocs-minify-plugin==0.8.0`.
- Added `overrides/main.html` (OpenGraph/Twitter cards, homepage `Course` JSON-LD, RSS announce banner, chapter metadata strip) + `docs/assets/og-card.svg`.
- Built `scripts/generate_platform_data.py` generating `docs/assets/data/graph.json` (**177 nodes, 687 edges**), `docs/assets/data/flashcards.json` (**322 cards**), `docs/llms.txt`, `docs/llms-full.txt`, and `docs/robots.txt`.

### Phase 2–4 — Complete Hinglish Curriculum (24 Parts, 177 Markdown Pages, ~154K Words)
- **Digital Garden & Learning Tools:** `docs/garden/` (index, updates, TILs, reading-list, tools, history), `docs/atlas-graph.md`, `docs/flashcards.md`, `docs/glossary.md`, and 11 `docs/cheatsheets/` pages (10 printable sheets + hub).
- **Curriculum Expansion (Parts 00–17):** Added Python Pydantic/Pytest/50-Q&A, Linux Bash & Regex, Information Theory & NumPy/Pandas/Scikit-Learn Toolkit, SQL EXPLAIN & `pgvector` & NoSQL/Redis, BPE Tokenization & MoE/Inference Optimization, Structured Outputs & Context Engineering, FastAPI SQLAlchemy/Auth/WebSockets, Contextual/GraphRAG/Multimodal RAG, 4-5 deep chapters each for LangChain 1.x / LangGraph 1.x / MCP 2.x / Agentic AI, Production Evals/Cost, Cloud/Nginx SSE, Top 50 DSA + completed `advanced-patterns.md`, Capacity Drills + AI System Designs IV (Designs 13–17).
- **Industry Showcase & New Parts (Parts 18–23):** Added 8 project walkthrough pages (`docs/projects/01..08`), rebuilt Part 19 Career Hub (Role Map, Question Banks, ML System Design, STAR answers, Resume templates, 90-Day Plan, Interactive Mock Interview timer), and added Parts 20–23 (`local-llms` with interactive `#atlas-vram-calc`, `fine-tuning`, `evals`, `ai-frontends`) plus 4 Jupyter/Colab notebooks (`notebooks/`).
- **Interactive Learning Engine (`extra.js` + `extra.css` + `mathjax.js`):**
  - 4 reading themes (**Dark Black**, **Blue Book Slate**, **Midnight Emerald**, **Daylight Light**) + toggleable snowfall + keyboard shortcuts (`?`, `🎲`/`r`).
  - Preserved `localStorage` compatibility (`atlas-progress-completed`, `atlas-quiz:*`), added streaks/XP/badges, Continue card, JSON Export/Import, Start Here 3-track wizard, Reading time pill, Related/Backlinks footer, and feedback widget.
  - Embedded `.atlas-quiz` across **108 chapters**; updated `docs/progress.md` registry to **128 tracked chapters**.

### Phase 5 — Verification Results (Post-Final-Edit, 2026-12-18)
- **All 8 Industry Project `pytest` Suites (`103/103 passed`):**
  - `01-python-foundations` (19), `02-fastapi-nvidia-llm` (9), `03-document-rag` (51), `04-production-rag` (8), `05-langchain-application` (6), `06-langgraph-agent` (4), `07-mcp-server` (3), `08-ai-engineering-capstone` (3).
- **Additional Code Execution:**
  - `docs/mathematics/linear-algebra-essentials.md` NumPy cosine/norm snippet executed cleanly (`numpy==2.5.5`).
  - `docs/databases/sql-exercises.md` 51/51 SQL queries verified in SQLite.
  - Live NVIDIA NIM (`https://integrate.api.nvidia.com/v1`) smoke calls verified earlier with env-only key (`nvidia/nemotron-3.5-bolt-e4b` chat 200 OK, `nvidia/nemotron-3.5-embed-1b` embed 200 OK).
- **MkDocs Strict Build:** `scripts/generate_platform_data.py` + `python -m mkdocs build --strict` -> **0 warnings, 0 errors** (`177` Markdown files, `178` built HTML files in `54.34s`).
- **Real Chrome Browser QA (`chrome-devtools-mcp` at Desktop 1440×900 & Mobile 390×844):**
  - Caught & fixed 3 real frontend issues: MathJax `processHtmlClass: "arithmatex"` (now typesetting 66 containers on linear algebra page), Mermaid double-render guard (eliminated `Mermaid render failed` console errors on `/rag/rag-introduction/` & math pages), and Knowledge Graph central gravity (eliminated border clamping across 177 nodes / 687 edges).
  - Verified `/`, `/atlas-graph/`, `/flashcards/` (322 cards), `/progress/` (`0/128` chapters, XP, streak), `/rag/rag-introduction/` (SVG loaded + Mermaid clean), `/mathematics/linear-algebra-essentials/` (LaTeX + `Blue Book Slate` theme switch), `/local-llms/quantization-and-vram-math/` (`#atlas-vram-calc` + quiz), and Mobile viewport (`0px` horizontal overflow).

## ⚠️ Honest limitations
1. **Docker Desktop:** Intentionally not installed by user to save disk space; `projects/08-ai-engineering-capstone/` Dockerfiles are validated by syntax/review for server/CI environments rather than locally built containers.
2. **GitHub API `/releases/latest` 404:** Material's repository badge pings `/releases/latest` on GitHub (`404` until a GitHub release tag is created — repo stars/forks metadata still loads 200 OK).
3. **Browser-local state:** Zero login/backend by design; learners should use the Progress Dashboard JSON Export/Import button before switching devices.

## 🎯 Exact next steps
1. Push `main` -> confirm GitHub Actions (`deploy.yml` and `ci.yml`) complete green on `https://github.com/23f2003236/AI-Engineering/actions`.
2. Re-verify live deployed site at `https://23f2003236.github.io/AI-Engineering/`.
