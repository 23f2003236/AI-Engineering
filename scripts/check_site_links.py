"""Check every internal href (relative, /AI-Engineering/... absolute, and #anchor) in built site/ HTML."""
from __future__ import annotations

import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SITE_PREFIX = "/AI-Engineering/"


class _LinkAndIdParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if attr_map.get("id"):
            self.ids.add(attr_map["id"])
        if tag == "a" and attr_map.get("name"):
            self.ids.add(attr_map["name"])
        if tag in ("a", "link", "area") and attr_map.get("href"):
            self.links.append(attr_map["href"])
        if tag in ("img", "script") and attr_map.get("src"):
            self.links.append(attr_map["src"])


_PAGE_ID_CACHE: dict[Path, set[str]] = {}


def _resolve_target(html_file: Path, raw_url: str) -> tuple[Path | None, str]:
    url = raw_url.strip()
    if not url or url.startswith(("#", "http://", "https://", "mailto:", "tel:", "javascript:", "data:")):
        if url.startswith("#") and len(url) > 1:
            return html_file, unquote(url[1:])
        return None, ""

    path_part, _, frag = url.partition("#")
    path_part = path_part.split("?", 1)[0]
    path_part = unquote(path_part)
    frag = unquote(frag)

    if path_part.startswith(SITE_PREFIX):
        rel = path_part[len(SITE_PREFIX) :]
        candidate = (SITE / rel).resolve()
    elif path_part.startswith("/"):
        candidate = (SITE / path_part.lstrip("/")).resolve()
    else:
        candidate = (html_file.parent / path_part).resolve()

    if candidate.is_dir():
        idx = candidate / "index.html"
        return (idx if idx.is_file() else candidate), frag
    if not candidate.exists() and not candidate.suffix:
        idx = candidate / "index.html"
        if idx.is_file():
            return idx, frag
    return candidate, frag


def main() -> int:
    if not SITE.is_dir():
        print("site/ directory not found; run mkdocs build first.", file=sys.stderr)
        return 1

    html_files = sorted(SITE.rglob("*.html"))
    parsed: dict[Path, _LinkAndIdParser] = {}

    for h in html_files:
        p = _LinkAndIdParser()
        p.feed(h.read_text(encoding="utf-8", errors="ignore"))
        parsed[h] = p
        _PAGE_ID_CACHE[h.resolve()] = p.ids

    broken: list[str] = []
    total_checked = 0
    for h in html_files:
        rel_src = h.relative_to(SITE).as_posix()
        # Skip executed standalone notebook iframe previews which contain external/inline refs
        if rel_src.startswith("assets/notebooks/"):
            continue
        p = parsed[h]
        for raw in p.links:
            target, frag = _resolve_target(h, raw)
            if target is None:
                continue
            total_checked += 1
            if not target.is_file():
                broken.append(f"{rel_src} -> missing target '{raw}' (resolved: {target})")
                continue
            if frag and target.suffix == ".html":
                ids = _PAGE_ID_CACHE.get(target.resolve())
                if ids is None:
                    np = _LinkAndIdParser()
                    np.feed(target.read_text(encoding="utf-8", errors="ignore"))
                    ids = np.ids
                    _PAGE_ID_CACHE[target.resolve()] = ids
                # Skip Material special anchors like __code / etc. if dynamically created; check real headings/ids
                if frag not in ids and not frag.startswith(("__span",)):
                    broken.append(f"{rel_src} -> broken anchor '{raw}' (id #{frag} not found in {target.name})")

    if broken:
        print(f"Found {len(broken)} broken internal links/anchors:", file=sys.stderr)
        for item in broken[:50]:
            print(f"::error ::{item}", file=sys.stderr)
        return 1

    print(f"Verified {total_checked} internal links/assets/anchors across {len(html_files)} HTML pages -> 0 broken.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
