# SOURCE_REGISTER

Har verified technical source ka record — version, verification date, aur notes ke saath.
**Rule:** version-sensitive claim bina entry ke book me nahi jaata. Verification date
`2026-12-18` hai jahan tak alag na likha ho.

| Topic | Source | Version / Detail | Verified | Notes |
|---|---|---|---|---|
| MkDocs | [mkdocs.org](https://www.mkdocs.org/) | 1.6.1 (installed, pinned) | 2026-12-18 | Build-tested this repo |
| Material for MkDocs | [squidfunk.github.io/mkdocs-material](https://squidfunk.github.io/mkdocs-material/) | 9.8.3 (installed, pinned) | 2026-12-18 | **EOL notice: 2027-05-05; successor = Zensical** — migration evaluated after 1.0 stable |
| pymdown-extensions | [facelessuser.github.io/pymdown-extensions](https://facelessuser.github.io/pymdown-extensions/) | 14.0 (installed, pinned) | 2026-12-18 | `mermaid_format` helper REMOVED — use `fence_code_format`; tabbed slugify = `!!python/object/apply:pymdownx.slugs.slugify []` |
| Mermaid.js | [mermaid.js.org](https://mermaid.js.org/intro/) | 11.17.2 (self-hosted vendor bundle) | 2026-12-18 | Theme-sync via extra.js (race-safe + graceful fallback); zero unpinned CDN fetches |
| MathJax | [mathjax.org](https://www.mathjax.org/) | 3.2.2 (self-hosted `tex-svg.js`) | 2026-12-18 | Self-hosted single-file bundle under `docs/assets/vendor/`; graceful no-op if unavailable |
| Blue Book (reference site) | [lyz-code.github.io/blue-book](https://lyz-code.github.io/blue-book/) | layout/design inspiration only | 2026-12-18 | mkdocs.yml inspected; design philosophy replicated, content original |
| NVIDIA hosted API | [docs.api.nvidia.com/nim/reference/llm-apis](https://docs.api.nvidia.com/nim/reference/llm-apis) | base URL `https://integrate.api.nvidia.com/v1` | 2026-12-18 | OpenAI-compatible; Bearer `nvapi-...`; streaming SSE |
| NVIDIA API Catalog | [build.nvidia.com](https://build.nvidia.com/) | live-verified `nvidia/nemotron-3.5-bolt-e4b` (chat), `nvidia/nemotron-3.5-lightning-30b-a3b` (reasoning), `nvidia/nemotron-3.5-embed-1b` (2048-dim embed) | 2026-12-18 | Some `/v1/models` entries return 404 without account function enablement; always test + keep `NVIDIA_MODEL` configurable via env |
| NVIDIA docs hub | [docs.nvidia.com](https://docs.nvidia.com/) | — | 2026-12-18 | NGC personal key ≠ hosted API key (separate key types) |
| Python | [docs.python.org/3](https://docs.python.org/3/) | 3.12.16 (sandbox runtime) | 2026-12-18 | All stdlib demos executed on this version |
| httpx | [python-httpx.org](https://www.python-httpx.org/) | installed (project 02 dep) | 2026-12-18 | Used in RealTransport + docs examples |
| FastAPI | [fastapi.tiangolo.com](https://fastapi.tiangolo.com/) | >=0.115 (project 02 dep) | 2026-12-18 | StreamingResponse SSE pattern verified via tests |
| Pydantic | [docs.pydantic.dev](https://docs.pydantic.dev/) | v2 API (`model_validate_json` examples) | 2026-12-18 | v1/v2 difference noted in chapters |
| pytest | [docs.pytest.org](https://docs.pytest.org/) | 9.0.2 (sandbox) | 2026-12-18 | Projects 01/02 suites executed |
| LangChain | [docs.langchain.com](https://docs.langchain.com/) | 1.7.0 (`langchain-core 1.9.5`, installed) | 2026-12-18 | `create_agent`, `@tool` Literal args, `BaseChatModel`, `with_structured_output`, `BaseCallbackHandler` verified + executed in Project 05 |
| LangGraph | [docs.langchain.com/oss/python/langgraph](https://docs.langchain.com/oss/python/langgraph/) | 1.3.4 (`langgraph-checkpoint 4.4.1`, installed) | 2026-12-18 | `StateGraph`, `InMemorySaver`, `interrupt()`, `Command(resume=...)` verified + executed in Project 06 & 08 |
| MCP | [modelcontextprotocol.io](https://modelcontextprotocol.io/) + [py.sdk.modelcontextprotocol.io](https://py.sdk.modelcontextprotocol.io/) | 2.3.0 (`MCPServer` + `Client`, installed) | 2026-12-18 | **v2 rename verified:** `FastMCP` -> `MCPServer` (`mcp.server.mcpserver`), `CallToolResult.is_error`, Streamable HTTP + STDIO; executed in Project 07 & 08 |
| pgvector | [github.com/pgvector/pgvector](https://github.com/pgvector/pgvector) | HNSW + cosine ops syntax | 2026-12-18 | SQL syntax verified against repo docs; not executed (needs PG server) |
| Chroma | [docs.trychroma.com](https://docs.trychroma.com/) | embedded client pattern | 2026-12-18 | Not executed in sandbox |
| FAISS | [github.com/facebookresearch/faiss](https://github.com/facebookresearch/faiss) | index types concept | 2026-12-18 | Concept-level only |
| sentence-transformers | [sbert.net](https://sbert.net/) | MiniLM pattern | 2026-12-18 | Not executed in sandbox |
| GitHub Actions / Pages | [docs.github.com](https://docs.github.com/en/pages) | actions v4/v5/upload-pages-artifact@v3/deploy-pages@v4 | 2026-12-18 | Live deploy verified: workflow run `50257929856` (commit `5711a48`, `Last-Modified: Fri, 18 Dec 2026 08:34:47 GMT`) serving ATLAS v2 (`sitemap.xml`, `llms.txt`, `feed_rss_created.xml`, `atlas-graph/` HTTP 200; 0 `YOUR_GITHUB_USERNAME` matches) |
| OpenAI API shape | [platform.openai.com/docs/api-reference/chat](https://platform.openai.com/docs/api-reference/chat) | chat/completions + streaming + sampling params | 2026-12-18 | Compatibility reference for provider-agnostic patterns |
| OWASP LLM Top 10 | [owasp.org LLM project](https://owasp.org/www-project-top-10-for-large-language-model-applications/) | security categories | 2026-12-18 | Security chapter taxonomy |
| SQLite | [sqlite.org](https://www.sqlite.org/) | 3.x via Python stdlib | 2026-12-18 | SQL chapter solutions **executed and verified** |

## Deprecated / removed APIs noted in the book

| API | Status | Replacement |
|---|---|---|
| `pymdownx.superfences.mermaid_format` | Removed in pymdownx 14 | `fence_code_format` |
| MCP HTTP+SSE transport | Deprecated (spec) | Streamable HTTP |
| `mcp.server.fastmcp.FastMCP` | Renamed in `mcp>=2.0` | `mcp.server.mcpserver.MCPServer` + `mcp.Client` |
| LangChain `LLMChain` / `AgentExecutor` / `initialize_agent` | Deprecated | `create_agent` + LangGraph |
| Pydantic v1 `.dict()` / `class Config` | Legacy | v2 `model_dump()` / `ConfigDict` |

## Execution evidence log (2026-12-18)

| What | How verified | Result |
|---|---|---|
| Site build | `mkdocs build --strict` | 0 warnings / 0 errors (all Markdown pages + custom 404 + SVGs + PNG cards + self-hosted vendor JS) |
| Live NVIDIA NIM calls | `https://integrate.api.nvidia.com/v1` (`ATLAS_MOCK=0` + `-m live`) | All 8 `@pytest.mark.live` smoke tests pass (`nemotron-3.5-bolt-e4b` chat + SSE stream, `nvidia/nemotron-3.5-embed-1b` with `input_type="passage"/"query"`) |
| Interactive features | localStorage completion + progress dashboard + 19 chapter quizzes + themes + snowfall | wired & active |
| Project 01 (`atlas_textkit`) | `pytest --cov=atlas_textkit` (`>=80%` gate) | 23 passed, 1 live passed (99.03% cov) |
| Project 02 (`fastapi-nvidia-llm`) | `pytest --cov=app` (`>=80%` gate) | 17 passed, 1 live passed (96.50% cov; handles empty SSE `choices: []` frames) |
| Project 03 (`doc_rag`) | `pytest --cov=doc_rag` (`>=80%` gate) | 52 passed, 1 live passed (92.29% cov; passes `input_type` for NVIDIA NIM embeddings) |
| Project 04 (`prod_rag`) | `pytest --cov=prod_rag` (`>=80%` gate) | 27 passed, 1 live passed (95.44% cov; passes `input_type` for NVIDIA NIM embeddings) |
| Project 05 (`atlas_langchain`) | `pytest --cov=atlas_langchain` (`>=80%` gate) | 13 passed, 1 live passed (96.31% cov) |
| Project 06 (`atlas_langgraph`) | `pytest --cov=atlas_langgraph` (`>=80%` gate) | 13 passed, 1 live passed (95.90% cov) |
| Project 07 (`atlas_mcp`) | `pytest --cov=atlas_mcp` (`>=80%` gate) | 28 passed, 1 live passed (97.76% cov) |
| Project 08 (`atlas_capstone`) | `pytest --cov=atlas_capstone` (`>=80%` gate) | 22 passed, 1 live passed (97.03% cov) |
| Chapter Python demos | automated extraction + execution script | 26 passed / 0 failed / 4 skipped (external deps) |
| SQL chapter solutions | SQLite in-memory execution script | all 51 exercises execute |

## Known unverified items (honest list)

- **GitHub Pages live workflow run (verified 2026-12-18)** — workflow run `50257929856` (`5711a48`) succeeded; `https://23f2003236.github.io/AI-Engineering/` serves ATLAS v2 (`Last-Modified: Fri, 18 Dec 2026 08:34:47 GMT`), `/sitemap.xml`, `/llms.txt`, `/feed_rss_created.xml`, and `/atlas-graph/` all return HTTP 200 with zero `YOUR_GITHUB_USERNAME` occurrences.
- **pgvector/Chroma/FAISS server code & Docker Compose** — syntax verified against docs; Docker Desktop was intentionally not installed by user to save local disk space.

## ATLAS v2 Verified Additions (2026-12-18)

| Topic | Source | Version | Verification Date | Notes |
|---|---|---|---|---|
| **mkdocs-rss-plugin** | PyPI / GitHub (`Guts/mkdocs-rss-plugin`) | `1.20.0` | 2026-12-18 | Generates `feed_rss_created.xml` + `feed_rss_updated.xml` cleanly inside `mkdocs build --strict` |
| **mkdocs-git-revision-date-localized-plugin** | PyPI / GitHub (`timvink/mkdocs-git-revision-date-localized-plugin`) | `1.8.0` | 2026-12-18 | Configured with `strict: false` + `fetch-depth: 0` in Actions |
| **mkdocs-redirects** | PyPI (`mkdocs/mkdocs-redirects`) | `1.2.3` | 2026-12-18 | Legacy URL alias map configured cleanly |
| **mkdocs-minify-plugin** | PyPI (`byrnereese/mkdocs-minify-plugin`) | `0.8.0` | 2026-12-18 | HTML/CSS/JS minification enabled in `mkdocs.yml` |
| **Material Tags (`material/tags`)** | Material for MkDocs built-in | `9.8.3` | 2026-12-18 | Verified `<!-- material/tags -->` index on `docs/tags.md` without deprecated `tags_file` key |
| **NumPy Vector Similarity Demo** | `docs/mathematics/linear-algebra-essentials.md` | `numpy==2.5.5` | 2026-12-18 | Executed locally (`cos(q, d1) = 0.5000`, `top-k: [1]`) |
| **Static Graph & Flashcards Extractor** | `scripts/generate_platform_data.py` | Python `3.12.3` | 2026-12-18 | Deterministic build outputs: nodes, edges, flashcards, stats, glossary, `llms.txt`, `llms-full.txt`, `robots.txt` |
| **MathJax SVG Bundle (Self-Hosted)** | `https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-svg.js` | `3.2.2` | 2026-12-18 | Self-hosted at `docs/assets/vendor/mathjax-3.2.2-tex-svg.js` (`sha256: d4295dc33744836935c1399feece5159577b34c5c8ffb9f1c6324cd82e03a882`, single-file zero external fonts) |
| **Mermaid Bundle (Self-Hosted)** | `https://cdn.jsdelivr.net/npm/mermaid@11.17.2/dist/mermaid.min.js` | `11.17.2` | 2026-12-18 | Self-hosted at `docs/assets/vendor/mermaid-11.17.2.min.js` (`sha256: 581ed7d74bd9048d0e8a91363927d72ef22942d7722546b27f7cc29e35390eb8`, zero unpinned CDN fetches) |
| **Pillow (OG PNG generator)** | [python-pillow.org](https://python-pillow.org/) | `13.0.0` (pinned) | 2026-12-18 | Generates `docs/assets/og-card.png` + 27 per-Part 1200×630 social cards (<300 KB) |
| **pytest-cov** | [pytest-cov.readthedocs.io](https://pytest-cov.readthedocs.io/) | `7.1.0` (pinned in `requirements-dev.txt`) | 2026-12-18 | Per-project >=80% line coverage gate across all 8 project suites |
| **NVIDIA NIM SSE & Embed Quirks** | [docs.api.nvidia.com](https://docs.api.nvidia.com/nim/reference/llm-apis) | live-verified 2026-12-18 | 2026-12-18 | NIM streams final usage chunk with `choices: []`; asymmetric embed models require `input_type="passage"/"query"` |
