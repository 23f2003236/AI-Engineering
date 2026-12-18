# PROJECT STATUS

**Last updated:** 2026-12-18 (ATLAS v2.0.0 — Full P0/P1/P2 Defect Pass, Trust, Hardening & Chrome WCAG QA Complete)
**Live URL:** https://23f2003236.github.io/AI-Engineering/

## ✅ Verified Platform Summary (`docs/assets/data/stats.json`)

- **Parts & Navigation:** **24 Parts** (`Part 00` – `Part 23`), **183 Markdown pages** (`217,735` words, `198` built HTML files incl. `404.html` and notebook previews), **10** printable Cheatsheets, **12** Digital Garden entries (RSS feed verified).
- **Interactive Learning:** **117 embedded quizzes**, **675 spaced-repetition flashcards** (`>= 25w` answers, `>= 15` per Part / `>= 25` for Parts 09–15, `0` under 20 words), **256 YAML glossary terms** (`docs/data/glossary.yml` + site-wide hover tooltips), **14 executed Jupyter/Colab notebooks** (`nbconvert` + HTML previews).
- **Career Hub:** **125 Q&As** across Career Hub, **8 full STAR stories**, **15 ML/AI System Design guides**, downloadable ATS `.docx` resume, role skills matrix, week-by-week 90-day plan, and Mock Interview simulator (weak topics + no-JS fallback).
- **Self-Hosted & PNG Assets:** **1200×630 `docs/assets/og-card.png`** + **27 per-Part PNGs**, pinned **MathJax `3.2.2`** (`tex-svg.js`) and **Mermaid `11.17.2`** self-hosted under `docs/assets/vendor/` (0 CDN script dependencies).
- **Accessibility & Hardening:** `lang="en-IN"`, `glightbox`, per-Part `verified_badges.json`, WCAG-AA contrast across all 4 themes (`0` critical/serious `axe-core` violations across 20 theme-page combinations), keyboard-accessible Knowledge Graph list, `prefers-reduced-motion` + wired Snow toggle, `scripts/check_claims.py`, `scripts/check_site_links.py`, Hinglish `cspell` (0 issues), `lychee` + `lighthouse` CI workflows.

## 🧪 Executed Verification Results (Post-Final-Edit, 2026-12-18)

- **All 8 Industry Project `pytest` Suites (`>= 80%` `pytest-cov` gate on `src/`):**
  - `01-python-foundations`: `23 passed, 1 live skipped` (**99.03%** coverage)
  - `02-fastapi-nvidia-llm`: `17 passed, 1 live skipped` (**96.50%** coverage)
  - `03-document-rag`: `52 passed, 1 live skipped` (**92.29%** coverage)
  - `04-production-rag`: `27 passed, 1 live skipped` (**95.44%** coverage)
  - `05-langchain-application`: `13 passed, 1 live skipped` (**96.31%** coverage)
  - `06-langgraph-agent`: `13 passed, 1 live skipped` (**95.90%** coverage)
  - `07-mcp-server`: `28 passed, 2 skipped` (`1` unprivileged Windows symlink skip + `1` live NIM; `29` non-live collected; **97.76%** coverage)
  - `08-ai-engineering-capstone`: `22 passed, 1 live skipped` (**97.03%** coverage)
  - *(Note: all 8 `@pytest.mark.live` smoke tests pass when `NVIDIA_API_KEY` is exported in env.)*
- **Notebooks:** `python scripts/execute_notebooks.py` -> **14/14 passed** (`executed=14, skipped=0, failed=0`).
- **Site Build & Integrity:** `scripts/generate_og_cards.py`, `scripts/generate_platform_data.py`, `scripts/check_claims.py`, `mkdocs build --strict` (**0 warnings/errors**), `scripts/check_site_links.py` (**55,077** internal links/assets/anchors across **198** HTML pages -> **0 broken**), `properdocs 1.6.7` dry-run branch **exit 0**.
- **Real Chrome QA (`390×844` & `1440×900`, all 4 themes):** **56/56 matrix checks passed**, **10/10 glossary tooltip chapters verified**, **offline third-party-blocked check passed (`js_errors: 0`)**, **`axe-core` WCAG 2.0 A/AA -> `0` critical/serious violations across all 4 themes**.

## ⚠️ Honest remaining notes
1. **Material `offline` plugin:** Intentionally NOT enabled after source inspection showed it sets `use_directory_urls = False` and injects an unpinned `unpkg.com/iframe-worker/shim` script.
2. **Giscus discussions:** Scaffolded disabled (`enabled: false`) in `mkdocs.yml` until repository Discussions + IDs are configured by the owner.
3. **GitHub Release UI / tag `v2.0.0`:** Annotated tag `v2.0.0` pushed to GitHub; publishing a formal Release entry on the Releases UI (or via GitHub token) resolves the `/releases/latest` 404 from Material's repo badge.
