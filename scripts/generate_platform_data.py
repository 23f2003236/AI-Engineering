"""Generate static platform artifacts for AI Engineering Atlas:
- docs/assets/data/graph.json      (nodes, reading times, outgoing links, backlinks)
- docs/assets/data/flashcards.json (interview Q&As extracted across chapters)
- docs/llms.txt                    (LLM-readable book index)
- docs/llms-full.txt               (compact combined Markdown digest)
- docs/robots.txt                  (crawler rules + sitemap pointer)
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DATA_DIR = DOCS / "assets" / "data"
SITE_URL = "https://23f2003236.github.io/AI-Engineering/"

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)
Q_BOLD_RE = re.compile(
    r"^\*\*Q\d+\.\s*(.+?)\*\*\s*\n+\*Answer:\*\s*(.+?)(?=\n\n(?:\*\*Q|\#\#|\<div)|$)",
    re.M | re.S,
)
Q_NUM_RE = re.compile(
    r"^\d+\.\s+\*\*(.+?\?)\*\*\s*\n+\s*\*Answer:\*\s*(.+?)(?=\n\n|\n\d+\.|\Z)",
    re.M | re.S,
)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    m = FM_RE.match(text)
    if not m:
        return {}, text
    meta: dict = {}
    current_key = None
    for line in m.group(1).splitlines():
        if re.match(r"^\s*-\s+", line) and current_key:
            meta.setdefault(current_key, []).append(line.split("-", 1)[1].strip())
        elif ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            current_key = k
            if v:
                meta[k] = v
    return meta, text[m.end() :]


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


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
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

    # First pass: collect nodes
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

        # Extract flashcards from interview Q&A blocks
        for pat in (Q_BOLD_RE, Q_NUM_RE):
            for q_match in pat.finditer(body):
                q_text = " ".join(q_match.group(1).split())
                a_text = " ".join(q_match.group(2).split())
                if len(q_text) > 10 and len(a_text) > 15:
                    flashcards.append(
                        {
                            "id": f"{part}:{len(flashcards)+1}",
                            "part": part,
                            "chapter": title,
                            "url": url,
                            "question": q_text,
                            "answer": a_text[:700],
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
    (DATA_DIR / "graph.json").write_text(json.dumps(graph_payload, indent=2), encoding="utf-8")

    # Deduplicate flashcards by question text
    unique_cards: list[dict[str, str]] = []
    seen_q: set[str] = set()
    for card in flashcards:
        key = card["question"].lower()
        if key not in seen_q:
            seen_q.add(key)
            unique_cards.append(card)

    (DATA_DIR / "flashcards.json").write_text(
        json.dumps({"count": len(unique_cards), "cards": unique_cards}, indent=2),
        encoding="utf-8",
    )
    (DOCS / "llms.txt").write_text("\n".join(llms_lines) + "\n", encoding="utf-8")
    (DOCS / "llms-full.txt").write_text("\n".join(full_chunks) + "\n", encoding="utf-8")
    (DOCS / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n",
        encoding="utf-8",
    )
    print(f"Generated graph.json ({len(pages)} nodes, {len(edges)} edges), flashcards.json ({len(unique_cards)} cards), llms.txt, robots.txt")


if __name__ == "__main__":
    main()
