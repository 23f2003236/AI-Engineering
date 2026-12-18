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

- **19-part curriculum** — CS foundations → Python → Maths/ML → Databases/SQL → Deep
  Learning/LLMs → Generative AI → NVIDIA NIM → FastAPI → RAG (deepest module) →
  LangChain/LangGraph/MCP/Agents → Production/LLMOps → DevOps → DSA → System Design →
  Interview prep
- **Blue Book-inspired three-column layout** — left curriculum nav, main reading area,
  right auto-TOC
- **Dark/light themes** with system preference detection + persistence
- **Mermaid diagrams** (theme-synced), **MathJax maths**, syntax-highlighted code with
  copy buttons
- **Browser-local quizzes + chapter completion tracking** (localStorage; koi fake
  backend/login nahi — honest local feature)
- **Full-text search** with suggestions/highlighting
- **Windows PowerShell + Linux Bash tabs** throughout — dono OS ke learners ke liye
- **Runnable projects** with executed test results ([projects/](projects/))
- **Anti-hallucination discipline** — [SOURCE_REGISTER.md](SOURCE_REGISTER.md) me har
  verified source/version/date recorded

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
├── .github/workflows/deploy.yml   # GitHub Actions → Pages
├── docs/                          # 76 pages: pura curriculum (Hinglish) + SVGs + quizzes
├── overrides/404.html             # custom 404 page
├── projects/                      # 8 runnable codebases + 103 passing tests
│   ├── 01-python-foundations/     # atlas_textkit package (19 tests ✅)
│   ├── 02-fastapi-nvidia-llm/     # NVIDIA gateway (9 tests ✅ + mock mode)
│   ├── 03-document-rag/           # Document RAG Assistant (51 tests ✅)
│   ├── 04-production-rag/         # Production Hybrid RAG + Eval (8 tests ✅)
│   ├── 05-langchain-application/  # LangChain 1.7.0 create_agent app (6 tests ✅)
│   ├── 06-langgraph-agent/        # LangGraph 1.3.4 Research Agent (4 tests ✅)
│   ├── 07-mcp-server/             # MCP 2.3.0 Server + Security Guards (3 tests ✅)
│   └── 08-ai-engineering-capstone/# Multi-Tenant Capstone + Docker (3 tests ✅)
├── mkdocs.yml                     # site config + complete nav
├── requirements.txt               # pinned build deps
├── CONTENT_MATRIX.md              # per-chapter status tracker
├── PROJECT_STATUS.md              # session log: kya done, kya next
├── SOURCE_REGISTER.md             # verified sources + dates
└── CONTRIBUTING.md
```

## 📖 Curriculum map

| Part | Topic | Part | Topic |
|---|---|---|---|
| 00 | How to use + roadmap + progress | 10 | LangChain |
| 01 | CS foundations | 11 | LangGraph |
| 02 | Python zero→advanced | 12 | MCP |
| 03 | Maths + ML foundations | 13 | Agentic AI |
| 04 | Databases + SQL | 14 | Production AI & LLMOps |
| 05 | Deep learning + LLM internals | 15 | DevOps & deployment |
| 06 | Generative AI engineering | 16 | DSA for interviews |
| 07 | NVIDIA API / NIM | 17 | AI system design |
| 08 | FastAPI backend | 18 | Industry projects |
| 09 | RAG (deepest module) | 19 | Interview preparation |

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
| `mkdocs build --strict` | **zero warnings (76 pages)** |

## 💡 Philosophy

> **"Don't just teach someone how to use AI libraries. Teach them how AI systems work,
> why they work, how to engineer them, how to debug them, and how to build
> production-grade systems from scratch."**

The objective is understanding, implementation and engineering maturity.

## 📄 License

[MIT](LICENSE) — free to learn, share, and adapt.
