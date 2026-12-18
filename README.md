# 🧭 AI Engineering Atlas

**A Complete Beginner-to-Advanced, Production-Ready and Interview-Focused AI Engineering Book**

> *Learn AI Engineering from First Principles. Build Real Systems. Understand Everything.*

Yeh ek complete, self-contained AI Engineering book hai — MkDocs Material par bana,
GitHub Pages par deploy hota hua, aur **natural Hinglish** me likha hua. Ek beginner yahan
se AI Engineering seekh sakta hai bina YouTube tutorials, bina paid courses, bina scattered
documentation ke.

**Live site (GitHub Pages):** [https://23f2003236.github.io/AI-Engineering/](https://23f2003236.github.io/AI-Engineering/)

---

## ✨ Features

- **24-part curriculum (Parts 00–23)** — CS foundations → Python → Maths/ML Toolkit → Databases/SQL → Deep Learning/LLMs → Generative AI → NVIDIA NIM → FastAPI → RAG (deepest module) → LangChain 1.x / LangGraph 1.x / MCP 2.x / Agentic AI → Production AI & LLMOps → DevOps → DSA → System Design → 8 Industry Projects → Career Hub → Open-Source Local LLMs → Fine-Tuning/Alignment → Evals/LLM-as-Judge → AI Frontends
- **Digital Garden, Cheatsheets & Platform Hubs** — Interactive Knowledge Graph (`atlas-graph`), 322 Spaced-Repetition Flashcards, 10 Printable Cheatsheets, A–Z Glossary, Digital Garden (`garden/`), Start Here Track Wizard, Reading Time pill & Related/Backlinks footer
- **Blue Book-inspired three-column layout** — left curriculum nav (`>` chevrons), main reading area, right auto-TOC
- **4 Reading Themes + Subtle Snowfall** (`Dark Black`, `Blue Book Slate`, `Midnight Emerald`, `Daylight Light` + system detection + localStorage persistence)
- **Mermaid diagrams**, **MathJax maths**, 5 custom SVG diagrams/cards, syntax-highlighted code with copy buttons
- **Gamified Browser-Local Learning Engine** — 108 embedded quizzes, chapter completion tracking, XP, streaks, badges, and JSON Export/Import (`localStorage`; zero fake backend/login)
- **Full-text search** + **SEO / LLM-friendly outputs** (`sitemap.xml`, `feed_rss_created.xml`, `llms.txt`, `llms-full.txt`, `robots.txt`)
- **Windows PowerShell + Linux Bash tabs** throughout — dono OS ke learners ke liye
- **Runnable projects + Colab notebooks** — 8 codebases with executed tests ([projects/](projects/)) + 4 interactive notebooks ([notebooks/](notebooks/))
- **Anti-hallucination discipline** — [SOURCE_REGISTER.md](SOURCE_REGISTER.md) me har verified source/version/date recorded

## 🚀 Local development

=== "Windows PowerShell"

    ```powershell
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    mkdocs serve          # http://127.0.0.1:8000
    ```

=== "Linux / Bash"

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    mkdocs serve          # http://127.0.0.1:8000
    ```

Strict build (CI ke barabar — warnings fail karte hain):

```bash
mkdocs build --strict
```

Versions verified 2026-12-18: `mkdocs==1.6.1`, `mkdocs-material==9.8.3`,
`pymdown-extensions==14.0` (pinned in [requirements.txt](requirements.txt)).

## 📦 Deploy to GitHub Pages (apne repo se)

Is book ka deploy workflow already hai:
[.github/workflows/deploy.yml](.github/workflows/deploy.yml) — push to `main` par
strict build + Pages publish karta hai. **Setup:**

1. GitHub par naya repository banao (e.g., `AI-Engineering-Atlas`).
2. `mkdocs.yml` me `repo_url` / `repo_name` uncomment karke apna username/repo daalo.
3. Files commit + push karo:
   ```bash
   git init && git add . && git commit -m "feat: AI Engineering Atlas v0.1"
   git remote add origin https://github.com/23f2003236/AI-Engineering.git
   git push -u origin main
   ```
4. Repo **Settings → Pages → Source = GitHub Actions**.
5. Actions tab me `deploy` workflow green hone do → live URL verify karo.

Troubleshooting (404/paths): [docs Part 15](docs/devops/docker-cicd.md) +
[official Pages docs](https://docs.github.com/en/pages).

## 🗂️ Repository structure

```text
├── .github/workflows/deploy.yml   # GitHub Actions → strict build + GitHub Pages
├── .github/workflows/ci.yml       # PR CI check (projects pytest + mkdocs strict)
├── docs/                          # 177 Markdown pages: Parts 00–23, Garden, Cheatsheets, Flashcards, Graph, 108 quizzes + SVGs
├── notebooks/                     # 4 runnable Colab/Jupyter lab notebooks (.ipynb)
├── overrides/                     # custom main.html (OG/JSON-LD/meta strip) + 404.html
├── scripts/generate_platform_data.py # graph.json, flashcards.json, llms.txt, robots.txt
├── projects/                      # 8 runnable codebases + 103 passing tests
│   ├── 01-python-foundations/     # atlas_textkit package (19 tests ✅)
│   ├── 02-fastapi-nvidia-llm/     # NVIDIA gateway (9 tests ✅ + mock mode)
│   ├── 03-document-rag/           # Document RAG Assistant (51 tests ✅)
│   ├── 04-production-rag/         # Production Hybrid RAG + Eval (8 tests ✅)
│   ├── 05-langchain-application/  # LangChain 1.7.0 create_agent app (6 tests ✅)
│   ├── 06-langgraph-agent/        # LangGraph 1.3.4 Research Agent (4 tests ✅)
│   ├── 07-mcp-server/             # MCP 2.3.0 Server + Security Guards (3 tests ✅)
│   └── 08-ai-engineering-capstone/# Multi-Tenant Capstone + Docker (3 tests ✅)
├── mkdocs.yml                     # site config + complete nav + plugins
├── requirements.txt               # pinned build + plugin deps
├── CONTENT_MATRIX.md              # per-chapter status tracker
├── PROJECT_STATUS.md              # session log: kya done, kya next
├── SOURCE_REGISTER.md             # verified sources + dates
├── CHANGELOG.md                   # release history
└── CONTRIBUTING.md
```

## 📖 Curriculum map

| Part | Topic | Part | Topic |
|---|---|---|---|
| 00 | Platform hubs, roadmap, graph, flashcards, progress | 12 | MCP (`MCPServer` 2.x) |
| 01 | CS foundations, Linux/Bash, Regex | 13 | Agentic AI |
| 02 | Python zero→advanced, Pydantic, Pytest | 14 | Production AI & LLMOps |
| 03 | Maths, Info Theory, NumPy/Pandas & ML | 15 | DevOps, Cloud & Nginx |
| 04 | Databases, SQL, EXPLAIN, `pgvector`, Redis | 16 | DSA Top 50 & Patterns |
| 05 | Deep learning, BPE, Transformers, MoE | 17 | AI System Design (17 systems) & Drills |
| 06 | Generative AI engineering | 18 | 8 Industry Project Walkthroughs |
| 07 | NVIDIA API / NIM & Local Adapters | 19 | Career & Interview Hub (Role Map, Mock, 90-Day Plan) |
| 08 | FastAPI backend, SQLAlchemy, JWT, WS | 20 | Open-Source LLMs & Local Inference (Ollama/vLLM) |
| 09 | RAG (deepest module — Hybrid/Graph/Eval) | 21 | Fine-Tuning & Alignment (SFT/LoRA/QLoRA/DPO) |
| 10 | LangChain 1.x | 22 | LLM Evaluation & CI Gates |
| 11 | LangGraph 1.x | 23 | AI Frontends (SSE UI, Gradio, Streamlit, HF Spaces) |

## 📊 Status

[PROJECT_STATUS.md](PROJECT_STATUS.md) — kya complete hai, kya in-progress, exact next
steps. [CONTENT_MATRIX.md](CONTENT_MATRIX.md) — har chapter ka tracked status.

**Honesty note:** yeh book koi job guarantee nahi deti. NVIDIA free endpoints ke quotas
change ho sakte hain — model IDs use se pehle [build.nvidia.com](https://build.nvidia.com/)
par verify karo (process: [Part 07](docs/nvidia-nim/nvidia-setup.md)).

## 🧪 Verified test results (2026-12-18)

| Suite | Result |
|---|---|
| `projects/01-python-foundations` pytest | **19 passed** |
| `projects/02-fastapi-nvidia-llm` pytest | **9 passed** (mocked; CI-safe) |
| `projects/03-document-rag` pytest | **51 passed** (mocked; CI-safe) |
| `projects/04-production-rag` pytest | **8 passed** (golden-set eval + API) |
| `projects/05-langchain-application` pytest | **6 passed** (LangChain 1.7.0) |
| `projects/06-langgraph-agent` pytest | **4 passed** (LangGraph 1.3.4 HITL + retries) |
| `projects/07-mcp-server` pytest | **3 passed** (MCP 2.3.0 `MCPServer` + guards) |
| `projects/08-ai-engineering-capstone` pytest | **3 passed** (Capstone end-to-end) |
| SQL chapter solutions (SQLite) | **51/51 execute** |
| `mkdocs build --strict` | **zero warnings (177 Markdown pages / 178 HTML files)** |
| `scripts/generate_platform_data.py` | **177 graph nodes, 687 edges, 322 flashcards** |
| NumPy cosine demo (`linear-algebra-essentials.md`) | **executed cleanly (`numpy==2.5.5`)** |

## 💡 Philosophy

> **"Don't just teach someone how to use AI libraries. Teach them how AI systems work,
> why they work, how to engineer them, how to debug them, and how to build
> production-grade systems from scratch."**

The objective is understanding, implementation and engineering maturity.

## 📄 License

[MIT](LICENSE) — free to learn, share, and adapt.
