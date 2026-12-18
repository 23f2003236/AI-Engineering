"""Generate static platform artifacts for AI Engineering Atlas:
- docs/assets/data/graph.json      (nodes, reading times, outgoing links, backlinks)
- docs/assets/data/flashcards.json (interview Q&As extracted across chapters)
- docs/assets/data/stats.json      (measured site, notebook, project, test, glossary & Q&A metrics)
- docs/llms.txt                    (LLM-readable book index)
- docs/llms-full.txt               (compact combined Markdown digest)
- docs/robots.txt                  (crawler rules + sitemap pointer)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DATA_DIR = DOCS / "assets" / "data"
SITE_URL = "https://23f2003236.github.io/AI-Engineering/"

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
Q_BOLD_RE = re.compile(
    r"^\*\*Q\d+\.\s*(.+?)\*\*\s*\n+\*Answer:\*\s*(.+?)(?=\n\n(?:\*\*Q|\#{1,6}\s|\<div|---)|\Z)",
    re.M | re.S,
)
Q_NUM_RE = re.compile(
    r"^\d+\.\s+\*\*([^\n]+?\?)\*\*\s*\n+\s*\*Answer:\*\s*(.+?)(?=\n\n|\n\d+\.|\Z)",
    re.M | re.S,
)
TAG_SUFFIX_RE = re.compile(r"\s*`?\[tags:\s*([^\]]+)\]`?\s*$", re.I)

PART_DEFAULT_DIFFICULTY = {
    "computer-science": "beginner",
    "python": "beginner",
    "mathematics": "intermediate",
    "machine-learning": "intermediate",
    "databases": "intermediate",
    "deep-learning": "intermediate",
    "generative-ai": "intermediate",
    "nvidia-nim": "intermediate",
    "fastapi": "intermediate",
    "rag": "intermediate",
    "langchain": "intermediate",
    "langgraph": "advanced",
    "mcp": "advanced",
    "agentic-ai": "advanced",
    "production-ai": "advanced",
    "devops": "intermediate",
    "dsa": "intermediate",
    "system-design": "advanced",
    "projects": "intermediate",
    "interview-preparation": "intermediate",
    "local-llms": "intermediate",
    "fine-tuning": "advanced",
    "evals": "intermediate",
    "ai-frontends": "beginner",
}
PARTS_HIGH_BAR = {"rag", "langchain", "langgraph", "mcp", "agentic-ai", "production-ai", "devops"}

PROJECT_META = [
    ("01-python-foundations", "01", "Python Engineering Toolkit", "01-python-toolkit/", "OOP, typing, CLI, pytest"),
    ("02-fastapi-nvidia-llm", "02", "NVIDIA LLM API Gateway", "02-nvidia-gateway/", "FastAPI, NVIDIA NIM, SSE, retries"),
    ("03-document-rag", "03", "Document RAG Assistant", "03-document-rag/", "Chunking, embeddings, SQLite vectors, HF Spaces"),
    ("04-production-rag", "04", "Production Hybrid RAG", "04-production-rag/", "BM25 + Dense RRF, MMR, cache, golden eval"),
    ("05-langchain-application", "05", "LangChain 1.x App", "05-langchain-app/", "create_agent, @tool Literal, callbacks"),
    ("06-langgraph-agent", "06", "LangGraph Research Agent", "06-langgraph-agent/", "StateGraph, checkpoints, retry/fallback, interrupt()"),
    ("07-mcp-server", "07", "MCP 2.x Server & Client", "07-mcp-server/", "MCPServer, Client, path/SQL/token guards"),
    ("08-ai-engineering-capstone", "08", "AI Engineering Capstone", "08-ai-capstone/", "Auth, 429 rate-limit, Hybrid RAG, LangGraph+MCP, Docker"),
]


class _MkDocsIgnoreLoader(yaml.SafeLoader):
    pass


_MkDocsIgnoreLoader.add_multi_constructor(
    "tag:yaml.org,2002:python/",
    lambda loader, suffix, node: None,
)


def _write_lf(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    m = FM_RE.match(text)
    if not m:
        return {}, text
    try:
        loaded = yaml.safe_load(m.group(1))
        if isinstance(loaded, dict):
            return loaded, text[m.end() :]
    except Exception:
        pass
    return {}, text[m.end() :]


def page_url(rel_md: str) -> str:
    if rel_md == "index.md":
        return ""
    if rel_md.endswith("/index.md"):
        return rel_md[: -len("index.md")]
    return rel_md[:-3] + "/"


def extract_title(meta: dict, body: str, rel_md: str) -> str:
    if "title" in meta and isinstance(meta["title"], str):
        return meta["title"]
    m = re.search(r"^#\s+(.+)$", body, re.M)
    if m:
        return m.group(1).strip()
    return rel_md


def resolve_link(src_md: Path, target_rel: str) -> str | None:
    target_rel = unquote(target_rel)
    if target_rel.startswith(("http://", "https://", "/")):
        return None
    resolved = (src_md.parent / target_rel).resolve()
    try:
        rel = resolved.relative_to(DOCS.resolve()).as_posix()
    except ValueError:
        return None
    if rel.endswith(".md") and (DOCS / rel).is_file():
        return page_url(rel)
    return None


def _parse_pytest_collect(output: str) -> int:
    counts = [int(m.group(1)) for m in re.finditer(r"(?m)^tests/[^:\n]+:\s*(\d+)\s*$", output)]
    if counts:
        return sum(counts)
    node_lines = [ln for ln in output.splitlines() if "::test_" in ln]
    if node_lines:
        return len(node_lines)
    m_sum = re.search(r"(\d+)\s+tests?\s+collected", output)
    return int(m_sum.group(1)) if m_sum else 0


def collect_project_tests(reuse_existing: bool = False) -> list[dict]:
    stats_path = DATA_DIR / "stats.json"
    if reuse_existing and stats_path.is_file():
        existing = json.loads(stats_path.read_text(encoding="utf-8"))
        if isinstance(existing.get("project_details"), list) and len(existing["project_details"]) == len(PROJECT_META):
            return existing["project_details"]

    details: list[dict] = []
    for folder, num, name, walkthrough, stack in PROJECT_META:
        proj_dir = ROOT / "projects" / folder
        res_mock = subprocess.run(
            [sys.executable, "-m", "pytest", "-m", "not live", "--collect-only", "-q"],
            cwd=str(proj_dir),
            capture_output=True,
            text=True,
        )
        res_all = subprocess.run(
            [sys.executable, "-m", "pytest", "--collect-only", "-q"],
            cwd=str(proj_dir),
            capture_output=True,
            text=True,
        )
        if res_mock.returncode not in (0, 5) or res_all.returncode not in (0, 5):
            raise RuntimeError(
                f"pytest --collect-only failed for {folder}:\n{res_mock.stderr or res_all.stderr}"
            )
        mock_count = _parse_pytest_collect(res_mock.stdout)
        total_count = _parse_pytest_collect(res_all.stdout)
        details.append(
            {
                "num": num,
                "folder": folder,
                "name": name,
                "walkthrough": walkthrough,
                "stack": stack,
                "tests_ci_mock": mock_count,
                "tests_total": total_count,
                "live_smoke": max(0, total_count - mock_count),
            }
        )
    return details


def count_parts_in_nav() -> int:
    cfg = yaml.load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"), Loader=_MkDocsIgnoreLoader)
    nav = cfg.get("nav", [])
    keys = [list(item.keys())[0] for item in nav if isinstance(item, dict)]
    return sum(1 for k in keys if str(k).startswith("Part "))


def build_readme_curriculum_table() -> str:
    """Build Markdown curriculum table directly from mkdocs.yml nav: entries."""
    cfg = yaml.load((ROOT / "mkdocs.yml").read_text(encoding="utf-8"), Loader=_MkDocsIgnoreLoader)
    nav = cfg.get("nav", [])
    rows = [
        "| Section | Chapters | Entry Point |",
        "|---|---|---|",
    ]
    for item in nav:
        if not isinstance(item, dict):
            continue
        section, children = next(iter(item.items()))
        if not isinstance(children, list) or not children:
            continue
        first_entry = children[0]
        if isinstance(first_entry, dict):
            first_path = next(iter(first_entry.values()))
        else:
            first_path = str(first_entry)
        rows.append(f"| **{section}** | {len(children)} | [docs/{first_path}](docs/{first_path}) |")
    return "\n".join(rows)


def sync_readme_curriculum() -> None:
    readme_path = ROOT / "README.md"
    if not readme_path.is_file():
        return
    txt = readme_path.read_text(encoding="utf-8")
    begin = "<!-- BEGIN:NAV_CURRICULUM -->"
    end = "<!-- END:NAV_CURRICULUM -->"
    if begin not in txt or end not in txt:
        return
    table = build_readme_curriculum_table()
    updated = re.sub(
        re.escape(begin) + r".*?" + re.escape(end),
        f"{begin}\n{table}\n{end}",
        txt,
        flags=re.S,
    )
    if updated != txt:
        _write_lf(readme_path, updated)


def build_glossary_artifacts() -> int:
    """Validate docs/data/glossary.yml (>=200 terms) and emit docs/glossary.md + glossary.json."""
    yml_path = DOCS / "data" / "glossary.yml"
    if not yml_path.is_file():
        return count_glossary_terms()
    data = yaml.safe_load(yml_path.read_text(encoding="utf-8"))
    raw_terms = data.get("terms", []) if isinstance(data, dict) else []
    if len(raw_terms) < 200:
        raise SystemExit(f"Glossary check failed: {len(raw_terms)} terms (< 200 minimum)")

    entries: list[dict] = []
    md_rows: list[str] = []
    for item in sorted(raw_terms, key=lambda x: str(x["term"]).strip("`").lower()):
        term = str(item["term"]).strip()
        defn = str(item["definition"]).strip()
        ex = str(item["example"]).strip()
        link = str(item["link"]).strip()
        if not (DOCS / link).is_file():
            raise SystemExit(f"Glossary link broken for {term!r}: docs/{link} missing")
        aliases = [str(a).strip() for a in (item.get("aliases") or []) if str(a).strip()]
        chapter_url = page_url(link)
        chapter_label = link.rsplit("/", 1)[-1].replace(".md", "").replace("-", " ").title()
        entries.append(
            {
                "term": term,
                "aliases": aliases,
                "definition": defn,
                "example": ex,
                "link": link,
                "url": chapter_url,
                "chapter": chapter_label,
            }
        )
        safe_def = defn.replace("|", "\\|")
        safe_ex = ex.replace("|", "\\|")
        md_rows.append(
            f"| **{term}** | {safe_def}<br>*Example:* {safe_ex} | [{chapter_label}]({link}) |"
        )

    glossary_md = "\n".join(
        [
            "---",
            "title: A-Z Glossary",
            "description: Comprehensive Hinglish AI Engineering glossary generated from docs/data/glossary.yml.",
            "tags: [glossary, platform]",
            "---",
            "",
            "# 📖 A–Z Hinglish AI Engineering Glossary",
            "",
            f"Har technical concept (**{len(entries)} terms**) ka crisp Hinglish explanation, practical example, aur direct chapter link. "
            "Har chapter page par in terms ki pehli occurrence automatically interactive hover tooltip dikhati hai!",
            "",
            '<input id="atlas-glossary-filter" type="search" placeholder="Type to filter terms (e.g. RAG, MCP, KV Cache, LoRA, WAL)..." aria-label="Filter glossary terms" style="width:100%;padding:0.6rem 0.9rem;border-radius:10px;border:1px solid rgba(148,163,184,0.4);background:transparent;color:inherit;margin:0.5rem 0 1rem">',
            "",
            '<div id="atlas-glossary-list" markdown="1">',
            "",
            "| Term | Hinglish Definition & Example | Deep-Dive Chapter |",
            "|---|---|---|",
            *md_rows,
            "",
            "</div>",
            "",
        ]
    )
    _write_lf(DOCS / "glossary.md", glossary_md)
    _write_lf(
        DATA_DIR / "glossary.json",
        json.dumps({"count": len(entries), "terms": entries}, indent=2, ensure_ascii=False) + "\n",
    )
    return len(entries)


def count_glossary_terms() -> int:
    yml_path = DOCS / "data" / "glossary.yml"
    if yml_path.is_file():
        data = yaml.safe_load(yml_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("terms"), list):
            return len(data["terms"])
        if isinstance(data, list):
            return len(data)
    gl_md = DOCS / "glossary.md"
    if gl_md.is_file():
        return len(re.findall(r"(?m)^\|\s*\*\*[^|]+\*\*\s*\|", gl_md.read_text(encoding="utf-8")))
    return 0


def build_verified_badges() -> dict[str, dict[str, str]]:
    """Parse SOURCE_REGISTER.md into per-Part verification badges."""
    sr = ROOT / "SOURCE_REGISTER.md"
    entries: dict[str, tuple[str, str]] = {}
    if sr.is_file():
        for ln in sr.read_text(encoding="utf-8").splitlines():
            if not ln.startswith("|"):
                continue
            cols = [c.strip() for c in ln.strip("|").split("|")]
            if len(cols) >= 4 and re.match(r"^\d{4}-\d{2}-\d{2}$", cols[3]):
                topic = cols[0].strip("* ").lower()
                ver = cols[2].replace("`", "")
                entries[topic] = (cols[3], ver)

    def _pick(topic_key: str, fallback: str) -> tuple[str, str]:
        for k, val in entries.items():
            if topic_key in k:
                return val
        return ("2026-12-18", fallback)

    py_d, _ = _pick("python", "Python 3.12")
    lc_d, _ = _pick("langchain", "LangChain 1.7.0")
    lg_d, _ = _pick("langgraph", "LangGraph 1.3.4")
    mcp_d, _ = _pick("mcp", "MCP 2.3.0")
    nim_d, _ = _pick("nvidia hosted", "NVIDIA NIM v1")
    fa_d, _ = _pick("fastapi", "FastAPI + Pydantic v2")
    sql_d, _ = _pick("sqlite", "SQLite 3.x / pgvector")
    mk_d, _ = _pick("material", "MkDocs 1.6.1 / Material 9.8.3")

    return {
        "computer-science": {"date": py_d, "versions": "Python 3.12 · Git"},
        "python": {"date": py_d, "versions": "Python 3.12 · pytest 9.2 · Pydantic v2"},
        "mathematics": {"date": py_d, "versions": "NumPy · Python 3.12"},
        "machine-learning": {"date": py_d, "versions": "NumPy · Pandas · scikit-learn"},
        "databases": {"date": sql_d, "versions": "SQLite 3.x (51 queries run) · pgvector"},
        "deep-learning": {"date": py_d, "versions": "Transformers · BPE · Python 3.12"},
        "generative-ai": {"date": nim_d, "versions": "OpenAI-compat · NVIDIA NIM v1"},
        "nvidia-nim": {"date": nim_d, "versions": "integrate.api.nvidia.com/v1"},
        "fastapi": {"date": fa_d, "versions": "FastAPI 0.168+ · Pydantic v2"},
        "rag": {"date": sql_d, "versions": "BM25 + Dense RRF · SQLite/pgvector"},
        "langchain": {"date": lc_d, "versions": "LangChain 1.7.0 · langchain-core 1.9.5"},
        "langgraph": {"date": lg_d, "versions": "LangGraph 1.3.4"},
        "mcp": {"date": mcp_d, "versions": "MCP SDK 2.3.0 (MCPServer)"},
        "agentic-ai": {"date": lg_d, "versions": "LangChain 1.7.0 · LangGraph 1.3.4"},
        "production-ai": {"date": nim_d, "versions": "httpx · Retry · Evals"},
        "devops": {"date": mk_d, "versions": "GitHub Actions · Nginx · Docker"},
        "dsa": {"date": py_d, "versions": "Python 3.12 executed"},
        "system-design": {"date": nim_d, "versions": "Distributed Architecture + Drills"},
        "projects": {"date": py_d, "versions": "8 Suites · >=80% pytest-cov"},
        "interview-preparation": {"date": py_d, "versions": "Career Hub · Flashcards"},
        "local-llms": {"date": py_d, "versions": "GGUF · AWQ · Ollama · vLLM"},
        "fine-tuning": {"date": py_d, "versions": "SFT · LoRA/QLoRA · DPO"},
        "evals": {"date": py_d, "versions": "Recall@k · MRR · LLM-as-Judge"},
        "ai-frontends": {"date": fa_d, "versions": "Fetch SSE · Gradio · HF Spaces"},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Atlas static data & measured stats.")
    parser.add_argument(
        "--reuse-test-counts",
        action="store_true",
        help="Reuse existing stats.json project test counts (for docs-only deploys without pytest/project deps).",
    )
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    glossary_count = build_glossary_artifacts()
    pages: dict[str, dict] = {}
    edges: list[dict[str, str]] = []
    backlinks: dict[str, list[dict[str, str]]] = {}
    flashcards: list[dict[str, str]] = []
    llms_lines = [
        "# AI Engineering Atlas",
        "",
        "> Free beginner-to-advanced, production-ready & interview-focused AI Engineering book in Hinglish.",
        f"> Live URL: {SITE_URL}",
        "",
        "## Chapters",
    ]
    full_chunks = ["# AI Engineering Atlas — Full Digest", ""]

    md_files = sorted(
        p for p in DOCS.rglob("*.md") if not p.relative_to(DOCS).as_posix().startswith(("assets/",))
    )

    quiz_count = 0
    interview_qas = 0
    sql_exercises = 0
    cheatsheets_count = 0
    raw_cache: dict[Path, tuple[dict, str, str, str]] = {}

    for p in md_files:
        rel = p.relative_to(DOCS).as_posix()
        raw = p.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        title = extract_title(meta, body, rel)
        url = page_url(rel)
        words = len(body.split())
        read_min = max(1, round(words / 180))
        part = rel.split("/")[0] if "/" in rel else "root"
        tags = meta.get("tags", []) if isinstance(meta.get("tags"), list) else []

        quiz_count += len(re.findall(r'<div\s+class="atlas-quiz"', body))
        if rel.startswith("interview-preparation/"):
            interview_qas += len(re.findall(r"(?m)^\*\*Q\d+\.", body))
        if rel == "databases/sql-exercises.md":
            sql_exercises = len(re.findall(r"(?m)^\*\*E\d+\.", body))
        if rel.startswith("cheatsheets/") and rel != "cheatsheets/index.md":
            cheatsheets_count += 1

        pages[url] = {
            "url": url,
            "path": rel,
            "title": title,
            "part": part,
            "words": words,
            "reading_min": read_min,
            "tags": tags,
            "difficulty": meta.get("difficulty", ""),
            "status": meta.get("status", ""),
        }
        raw_cache[p] = (meta, body, title, url)
        llms_lines.append(f"- [{title}]({SITE_URL}{url}) ({read_min} min read)")

        # Extract flashcards from interview Q&A blocks (curriculum Parts 01-23)
        if part not in ("root", "garden", "cheatsheets"):
            ch_diff = str(meta.get("difficulty") or PART_DEFAULT_DIFFICULTY.get(part, "intermediate")).lower()
            base_tags = [str(t).strip().lower() for t in tags if str(t).strip()]
            for pat in (Q_BOLD_RE, Q_NUM_RE):
                for q_match in pat.finditer(body):
                    q_text = " ".join(q_match.group(1).split())
                    a_raw = " ".join(q_match.group(2).split())
                    card_tags = list(base_tags)
                    tm = TAG_SUFFIX_RE.search(a_raw)
                    if tm:
                        extra_tags = [t.strip().lower() for t in tm.group(1).split(",") if t.strip()]
                        for et in extra_tags:
                            if et not in card_tags:
                                card_tags.append(et)
                        a_text = a_raw[: tm.start()].strip()
                    else:
                        a_text = a_raw
                    if part not in card_tags:
                        card_tags.insert(0, part)
                    if len(q_text) > 10 and len(a_text) > 15:
                        flashcards.append(
                            {
                                "id": f"{part}:{len(flashcards)+1}",
                                "part": part,
                                "chapter": title,
                                "url": url,
                                "difficulty": ch_diff,
                                "tags": card_tags[:6],
                                "question": q_text,
                                "answer": a_text[:900],
                            }
                        )

        # Compact digest for llms-full.txt (first ~45 lines per non-exercise chapter)
        if rel != "databases/sql-exercises.md":
            snippet = "\n".join(body.strip().splitlines()[:45])
            full_chunks.append(f"---\n## {title} ({SITE_URL}{url})\n\n{snippet}\n")

    # Second pass: resolve links & backlinks
    seen_edges: set[tuple[str, str]] = set()
    outgoing: dict[str, list[dict[str, str]]] = {u: [] for u in pages}
    for p, (_, body, src_title, src_url) in raw_cache.items():
        for m in LINK_RE.finditer(body):
            dst_url = resolve_link(p, m.group(1))
            if dst_url is None or dst_url == src_url or dst_url not in pages:
                continue
            pair = (src_url, dst_url)
            if pair in seen_edges:
                continue
            seen_edges.add(pair)
            edges.append({"source": src_url, "target": dst_url})
            outgoing[src_url].append({"url": dst_url, "title": pages[dst_url]["title"]})
            backlinks.setdefault(dst_url, []).append({"url": src_url, "title": src_title})

    graph_payload = {
        "generated_pages": len(pages),
        "nodes": list(pages.values()),
        "edges": edges,
        "outgoing": outgoing,
        "backlinks": backlinks,
    }
    _write_lf(DATA_DIR / "graph.json", json.dumps(graph_payload, indent=2) + "\n")

    # Deduplicate flashcards by question text
    unique_cards: list[dict] = []
    seen_q: set[str] = set()
    for card in flashcards:
        key = card["question"].lower()
        if key not in seen_q:
            seen_q.add(key)
            unique_cards.append(card)

    # Validate flashcard distribution and answer depth
    by_part_lens: dict[str, list[int]] = {}
    for card in unique_cards:
        by_part_lens.setdefault(card["part"], []).append(len(card["answer"].split()))

    print("\nFlashcard Quality Table:")
    print(f"  {'Part':24s} | {'Cards':>5s} | {'MinW':>4s} | {'<20w':>4s} | Status")
    print("  " + "-" * 58)
    card_failures: list[str] = []
    for p_name in sorted(by_part_lens):
        lens = by_part_lens[p_name]
        cnt = len(lens)
        min_w = min(lens)
        under_20 = sum(1 for w in lens if w < 20)
        target_min = 25 if p_name in PARTS_HIGH_BAR else 15
        if cnt < 10 or under_20 > 0:
            status = "FAIL"
            card_failures.append(f"{p_name}: count={cnt} (min 10), <20w={under_20} (must be 0)")
        elif cnt < target_min or min_w < 25:
            status = f"WARN (target>={target_min}, min_w={min_w})"
        else:
            status = "PASS"
        print(f"  {p_name:24s} | {cnt:5d} | {min_w:4d} | {under_20:4d} | {status}")

    if card_failures:
        raise SystemExit("Flashcard quality check failed:\n  - " + "\n  - ".join(card_failures))

    _write_lf(
        DATA_DIR / "flashcards.json",
        json.dumps({"count": len(unique_cards), "cards": unique_cards}, indent=2) + "\n",
    )

    project_details = collect_project_tests(reuse_existing=args.reuse_test_counts)
    tests_ci_mock = sum(d["tests_ci_mock"] for d in project_details)
    tests_total = sum(d["tests_total"] for d in project_details)

    stats_payload = {
        "parts": count_parts_in_nav(),
        "pages": len(pages),
        "words": sum(n["words"] for n in pages.values()),
        "quizzes": quiz_count,
        "flashcards": len(unique_cards),
        "notebooks": len(list((ROOT / "notebooks").glob("*.ipynb"))),
        "projects": len(project_details),
        "tests": tests_ci_mock,
        "tests_total_including_live": tests_total,
        "glossary_terms": glossary_count,
        "interview_qas": interview_qas,
        "sql_exercises": sql_exercises,
        "cheatsheets": cheatsheets_count,
        "rag_chapters": sum(
            1 for n in pages.values() if n["part"] == "rag" and not n["path"].endswith("/index.md")
        ),
        "project_details": project_details,
    }
    _write_lf(DATA_DIR / "stats.json", json.dumps(stats_payload, indent=2) + "\n")
    _write_lf(DOCS / "llms.txt", "\n".join(llms_lines) + "\n")
    _write_lf(DOCS / "llms-full.txt", "\n".join(full_chunks) + "\n")
    _write_lf(DOCS / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n")
    _write_lf(
        DATA_DIR / "verified_badges.json",
        json.dumps(build_verified_badges(), indent=2) + "\n",
    )
    sync_readme_curriculum()

    print(
        f"Generated graph.json ({len(pages)} nodes, {len(edges)} edges), "
        f"flashcards.json ({len(unique_cards)} cards), "
        f"stats.json ({stats_payload['parts']} parts, {stats_payload['pages']} pages, "
        f"{stats_payload['words']} words, {tests_ci_mock} CI mock / {tests_total} total tests, "
        f"{stats_payload['notebooks']} notebooks, {stats_payload['glossary_terms']} glossary terms, "
        f"{stats_payload['interview_qas']} career Q&As), llms.txt, robots.txt"
    )


if __name__ == "__main__":
    main()
