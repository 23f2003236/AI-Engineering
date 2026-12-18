# 🧭 AI Engineering Atlas

[![CI](https://github.com/23f2003236/AI-Engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/23f2003236/AI-Engineering/actions/workflows/ci.yml)
[![Deploy GitHub Pages](https://github.com/23f2003236/AI-Engineering/actions/workflows/deploy.yml/badge.svg)](https://github.com/23f2003236/AI-Engineering/actions/workflows/deploy.yml)
[![Pages Live](https://img.shields.io/website?url=https%3A%2F%2F23f2003236.github.io%2FAI-Engineering%2F&label=Live%20Book)](https://23f2003236.github.io/AI-Engineering/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Learn AI Engineering from First Principles. Build Real Systems. Crack Interviews.**

**Live Reading Platform:** [https://23f2003236.github.io/AI-Engineering/](https://23f2003236.github.io/AI-Engineering/)

![AI Engineering Atlas Desktop Preview](docs/assets/preview-desktop.png)

## What Is This Book?

**AI Engineering Atlas** ek free, open-source, self-contained AI Engineering learning platform hai — **MkDocs Material** par built aur **natural Hinglish** (conversational Hindi explanations + exact English engineering terminology) me likha hua. Goal simple hai: koi bhi beginner scattered playlists ya paid bootcamps ke bina **Computer Science → Python → Maths → SQL/Vector DBs → Transformers → RAG → LangChain/LangGraph/MCP → Local LLMs & Fine-Tuning → Production System Design** first principles se seekh sake, real tested codebases run kare, aur interviews confidently handle kare.

Live measured platform totals (pages, words, quizzes, flashcards, notebooks, tests, glossary terms, Career Hub Q&As) automatically build time par [`docs/assets/data/stats.json`](docs/assets/data/stats.json) me emit hote hain so docs aur homepage kabhi drift na karein.

---

## Key Capabilities

- **Three-Column Blue Book Reader:** Collapsible left curriculum tree, comfortable reading canvas, sticky auto-generated right Table of Contents, 4 selectable themes (`Dark Black`, `Blue Book Slate`, `Midnight Emerald`, `Daylight Light`), and toggleable snowfall.
- **Interactive Learning Tools (`localStorage` — Zero Fake Backend):** Start Here 3-Track Wizard, embedded chapter quizzes, SM-2 Spaced-Repetition Flashcards ([`docs/flashcards.md`](docs/flashcards.md)), Interactive Knowledge Graph ([`docs/atlas-graph.md`](docs/atlas-graph.md)), Printable Cheatsheets ([`docs/cheatsheets/index.md`](docs/cheatsheets/index.md)), Hover Glossary ([`docs/glossary.md`](docs/glossary.md)), and Gamified Progress Dashboard with JSON Export/Import ([`docs/progress.md`](docs/progress.md)).
- **Digital Garden & Feeds:** Dated engineering TILs, verified release notes, reading list, RSS feed, and LLM discovery indexes ([`docs/llms.txt`](docs/llms.txt)).
- **Runnable Projects & Executable Notebooks:** Mock-first (`ATLAS_MOCK=1`) + optional live NVIDIA NIM (`integrate.api.nvidia.com/v1`) codebases in [`projects/`](projects/) and Colab-ready notebooks in [`notebooks/`](notebooks/).

---

## Curriculum Map

*Auto-generated directly from [`mkdocs.yml`](mkdocs.yml) `nav:` via [`scripts/generate_platform_data.py`](scripts/generate_platform_data.py):*

<!-- BEGIN:NAV_CURRICULUM -->
| Section | Chapters | Entry Point |
|---|---|---|
| **Part 00 — Platform & Hubs** | 9 | [docs/how-to-use-this-book.md](docs/how-to-use-this-book.md) |
| **Cheatsheets** | 11 | [docs/cheatsheets/index.md](docs/cheatsheets/index.md) |
| **Digital Garden** | 12 | [docs/garden/index.md](docs/garden/index.md) |
| **Part 01 — Computer Science Foundations** | 7 | [docs/computer-science/index.md](docs/computer-science/index.md) |
| **Part 02 — Python: Zero to Advanced** | 10 | [docs/python/index.md](docs/python/index.md) |
| **Part 03 — Mathematics & ML Foundations** | 9 | [docs/mathematics/index.md](docs/mathematics/index.md) |
| **Part 04 — Databases, DBMS & SQL** | 8 | [docs/databases/index.md](docs/databases/index.md) |
| **Part 05 — Deep Learning & LLM Foundations** | 8 | [docs/deep-learning/index.md](docs/deep-learning/index.md) |
| **Part 06 — Generative AI Engineering** | 7 | [docs/generative-ai/index.md](docs/generative-ai/index.md) |
| **Part 07 — NVIDIA API & NIM Engineering** | 4 | [docs/nvidia-nim/index.md](docs/nvidia-nim/index.md) |
| **Part 08 — FastAPI & Backend Engineering** | 7 | [docs/fastapi/index.md](docs/fastapi/index.md) |
| **Part 09 — Retrieval Augmented Generation** | 9 | [docs/rag/index.md](docs/rag/index.md) |
| **Part 10 — LangChain** | 6 | [docs/langchain/index.md](docs/langchain/index.md) |
| **Part 11 — LangGraph** | 6 | [docs/langgraph/index.md](docs/langgraph/index.md) |
| **Part 12 — Model Context Protocol** | 5 | [docs/mcp/index.md](docs/mcp/index.md) |
| **Part 13 — Agentic AI Engineering** | 8 | [docs/agentic-ai/index.md](docs/agentic-ai/index.md) |
| **Part 14 — Production AI & LLMOps** | 5 | [docs/production-ai/index.md](docs/production-ai/index.md) |
| **Part 15 — DevOps & Deployment** | 4 | [docs/devops/index.md](docs/devops/index.md) |
| **Part 16 — DSA for AI Interviews** | 6 | [docs/dsa/index.md](docs/dsa/index.md) |
| **Part 17 — AI System Design** | 8 | [docs/system-design/index.md](docs/system-design/index.md) |
| **Part 18 — Industry Projects** | 9 | [docs/projects/index.md](docs/projects/index.md) |
| **Part 19 — Career & Interview Hub** | 10 | [docs/interview-preparation/index.md](docs/interview-preparation/index.md) |
| **Part 20 — Open-Source LLMs & Local Inference** | 4 | [docs/local-llms/index.md](docs/local-llms/index.md) |
| **Part 21 — Fine-Tuning & Alignment** | 4 | [docs/fine-tuning/index.md](docs/fine-tuning/index.md) |
| **Part 22 — LLM Evaluation & Testing** | 3 | [docs/evals/index.md](docs/evals/index.md) |
| **Part 23 — AI Frontends & Demos** | 3 | [docs/ai-frontends/index.md](docs/ai-frontends/index.md) |
<!-- END:NAV_CURRICULUM -->

---

## Quick Start (Local Website Preview)

**Windows PowerShell:**

```powershell
git clone https://github.com/23f2003236/AI-Engineering.git
cd AI-Engineering
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/generate_platform_data.py --reuse-test-counts
mkdocs serve
```

**Linux / macOS Bash:**

```bash
git clone https://github.com/23f2003236/AI-Engineering.git
cd AI-Engineering
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_platform_data.py --reuse-test-counts
mkdocs serve
```

Open `http://127.0.0.1:8000` in your browser. To run the same strict validation CI runs:

```bash
python scripts/generate_platform_data.py --reuse-test-counts
mkdocs build --strict
```

---

## Running Industry Project Tests & Notebooks

Har project [`projects/`](projects/) directory me self-contained `pyproject.toml`, `.env.example`, aur offline deterministic mock tests (`-m "not live"`) ke saath aata hai, enforced with `>= 80%` `pytest-cov` line coverage on `src/`:

```bash
# Example: Project 04 (run inside project folder or pass -c pyproject.toml)
cd projects/04-production-rag
pip install -e ".[dev]"
pytest -m "not live" --cov=src --cov-fail-under=80 -q
```

Live NVIDIA NIM smoke tests (`@pytest.mark.live`) tab execute hote hain jab tum terminal session me apna key export karte ho (`NVIDIA_API_KEY` from [build.nvidia.com](https://build.nvidia.com/) — kabhi commit mat karna):

```bash
# Optional live mode (keys remain local env-only)
export NVIDIA_API_KEY="nvapi-..."
pytest -m live -q
```

Notebooks [`notebooks/`](notebooks/) me hain; CI automatically non-secret cells ko `jupyter nbconvert --execute` se execute aur HTML preview render karta hai.

---

## Deploying Your Own Fork to GitHub Pages

1. Fork [`23f2003236/AI-Engineering`](https://github.com/23f2003236/AI-Engineering) on GitHub.
2. Apne fork ke [`mkdocs.yml`](mkdocs.yml) me `site_url`, `repo_url`, aur `repo_name` apni GitHub ID / repo name par update karo.
3. Fork settings me **Settings → Pages → Build and deployment → Source = GitHub Actions** select karo.
4. `main` branch par push karte hi [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) strict build chalakar GitHub Pages par publish kar dega.
5. Path issues ya Nginx/Cloud hosting debugging ke liye [Part 15 — Docker & CI/CD](docs/devops/docker-cicd.md) aur [Part 15 — Cloud Deployment Hands-On](docs/devops/cloud-deployment-hands-on.md) dekho.

---

## How to Contribute

- **Hinglish Tone & Formatting:** Read [`docs/contributing/style-guide.md`](docs/contributing/style-guide.md) and [`CONTRIBUTING.md`](CONTRIBUTING.md).
- **Verified Versions Only:** Kisi bhi naye API ya package claim ko source URL aur verification date ke saath [`SOURCE_REGISTER.md`](SOURCE_REGISTER.md) me record karo ([`docs/verified-sources.md`](docs/verified-sources.md)).
- **Code of Conduct:** [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
- **Status & Coverage Trackers:** [`PROJECT_STATUS.md`](PROJECT_STATUS.md) · [`CONTENT_MATRIX.md`](CONTENT_MATRIX.md) · [`CHANGELOG.md`](CHANGELOG.md).

---

## License

Released under the [MIT License](LICENSE). Honesty policy: this resource builds genuine engineering depth and offers zero fake job guarantees.
