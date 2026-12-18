# Changelog

All notable updates to **AI Engineering Atlas** (`23f2003236/AI-Engineering`).

## v2.0.0 (2026-12-18) — Complete ATLAS v2 Defect Pass, Trust & Hardening Release
- **Live Deploy & PNG Social Previews (`P0.1`–`P0.2`):** Verified live GitHub Pages v2 deployment; replaced SVG preview with 1200x630 `docs/assets/og-card.png` + per-Part PNG cards in `docs/assets/og/`, complete OpenGraph (`og:image:width/height/alt`, `og:site_name`, `og:locale: en_IN`) and Twitter summary cards.
- **Deep Walkthroughs & >=80% Coverage Suites (`P0.3`–`P0.4`):** Rewrote all 8 Part 18 project walkthroughs (`>= 1,200` words each) using `pymdownx.snippets` live code includes, Mermaid architecture diagrams, failure modes, 100x scaling & 5+ interview Q&As. Expanded all 8 `pytest` suites with `>= 80%` `pytest-cov` enforcement + `@pytest.mark.live` NVIDIA NIM smoke tests.
- **Career Hub & 14 Executed Notebooks (`P0.5`–`P0.6`):** Expanded Career Hub with 8 STAR stories, 15 ML/AI System Design guides, ATS `.docx` resume template, Role Map, 90-day plan, 125+ Q&As, and Mock Interview simulator (`weak topics` + no-JS fallback). Grew `notebooks/` to 14 Colab/Jupyter notebooks executed in CI with HTML previews.
- **Measured Stats, Deep Flashcards, YAML Glossary, Digital Garden & Self-Hosted Assets (`P1.1`–`P1.7`):** Generated `stats.json` (zero drifted counts), 675 deep flashcards (`>= 25w`, zero parts `< 10`), `docs/data/glossary.yml` (`256` terms + site-wide hover tooltips), 12 dated Digital Garden pages (`10+` runnable TILs, 32 reading sources, release notes, 5 technical notes), rewritten `README.md` with auto-generated nav table, self-hosted pinned MathJax `3.2.2` (`tex-svg.js`) and Mermaid `11.17.2`, and expanded all thin Part indexes (`>= 350` words) + runnable code on technical pages.
- **Hardening, Accessibility, Integrity & CI (`P2`):** Enabled `glightbox`, `en-IN` language metadata, per-Part `verified_badges.json` pills driven by `SOURCE_REGISTER.md`, WCAG-AA contrast across all 4 themes, keyboard-accessible Knowledge Graph list, `prefers-reduced-motion` + wired Snow toggle, `scripts/check_claims.py`, and CI workflows (Link checker `lychee`, Hinglish Spellcheck, Lighthouse CI).

## 2026-12-18 — v1.1 (8 Projects + Blue Book UI + Live Pages)
- Completed Projects `04`–`08`, live NVIDIA verification (`nvidia/nemotron-3.5-bolt-e4b`, `nvidia/nemotron-3.5-embed-1b`).
- Configured Blue Book collapsible sidebar, 4 themes (`Dark Black`, `Blue Book Slate`, `Midnight Emerald`, `Daylight Light`), ambient snowfall, custom 404, 3 custom SVGs, and GitHub Pages deploy workflow.

## 2026-12-18 — v1.0 (Initial Curriculum)
- Initial Hinglish chapters across Parts 00–19, 51 executed SQL exercises, and Projects `01`–`03`.
