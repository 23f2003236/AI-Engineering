"""Fail CI if any Markdown claim (tests/cards/exercises/glossary/Q&As) contradicts measured stats.json."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATS = json.loads((ROOT / "docs" / "assets" / "data" / "stats.json").read_text(encoding="utf-8"))

SKIP_FILES = {
    "CHANGELOG.md",
    "AUDIT.md",
    "PROJECT_STATUS.md",
    "CONTENT_MATRIX.md",
    "SOURCE_REGISTER.md",
    "docs/garden/updates.md",
    "docs/garden/history.md",
}

CHECKS: list[tuple[str, re.Pattern[str], int, str]] = [
    (
        "CI test total",
        re.compile(r"\b(\d+)\s*/\s*(\d+)\s+[Pp]assing\s+[Tt]ests\b"),
        STATS["tests"],
        f"must match stats.json tests={STATS['tests']} (or use dynamic hydration)",
    ),
    (
        "SQL exercises count",
        re.compile(r"\b(\d+)\s+executed\s+SQL\s+exercises\b", re.I),
        STATS["sql_exercises"],
        f"must be <= {STATS['sql_exercises']}",
    ),
    (
        "Glossary terms count",
        re.compile(r"\b(\d+)\s+glossary\s+terms\b", re.I),
        STATS["glossary_terms"],
        f"must not exceed measured {STATS['glossary_terms']}",
    ),
    (
        "Flashcards count",
        re.compile(r"\b(\d+)\s+(?:flashcards|spaced-repetition cards)\b", re.I),
        STATS["flashcards"],
        f"must not exceed measured {STATS['flashcards']}",
    ),
    (
        "Notebook count",
        re.compile(r"\b(\d+)\s+executable\s+notebooks\b", re.I),
        STATS["notebooks"],
        f"must not exceed measured {STATS['notebooks']}",
    ),
]


def strip_code_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def main() -> int:
    failures: list[str] = []
    md_files = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]

    for path in md_files:
        rel = path.relative_to(ROOT).as_posix()
        if rel in SKIP_FILES:
            continue
        body = strip_code_fences(path.read_text(encoding="utf-8"))

        # Disallow stale placeholder tokens anywhere
        if "YOUR_GITHUB_USERNAME" in body:
            failures.append(f"{rel}: stale placeholder YOUR_GITHUB_USERNAME found")

        # Verify homepage uses dynamic data-atlas-stat rather than stale typed totals
        if rel == "docs/index.md":
            for marker in ("data-atlas-stat=\"parts\"", "data-atlas-stat=\"pages\"", "data-atlas-stat=\"projects_tests\""):
                if marker not in body:
                    failures.append(f"{rel}: missing dynamic stat marker {marker}")

        for label, pat, measured, note in CHECKS:
            for m in pat.finditer(body):
                val = int(m.group(1))
                # Allow historical project minimums/examples <= measured, fail inflated or exact mismatched X/X totals
                if label == "CI test total":
                    val2 = int(m.group(2))
                    if val != val2 or val != measured:
                        failures.append(f"{rel}: claim '{m.group(0)}' ({label}) stale vs measured {measured}")
                elif val > measured:
                    failures.append(f"{rel}: claim '{m.group(0)}' exceeds measured {measured} ({note})")

    # Enforce Career Hub advertised minimums from ground truth
    if STATS["interview_qas"] < 120:
        failures.append(f"Career Hub Q&As measured {STATS['interview_qas']} (< 120)")
    if STATS["glossary_terms"] < 200:
        failures.append(f"Glossary terms measured {STATS['glossary_terms']} (< 200)")
    if STATS["flashcards"] < 500:
        failures.append(f"Flashcards measured {STATS['flashcards']} (< 500)")
    if STATS["notebooks"] < 14:
        failures.append(f"Notebooks measured {STATS['notebooks']} (< 14)")

    if failures:
        print("CLAIM INTEGRITY CHECK FAILED:", file=sys.stderr)
        for f in failures:
            print(f"::error ::{f}", file=sys.stderr)
        return 1

    print(
        f"Claims verified cleanly against stats.json: "
        f"{STATS['pages']} pages, {STATS['tests']} CI mock tests ({STATS['tests_total_including_live']} incl. live), "
        f"{STATS['flashcards']} flashcards, {STATS['glossary_terms']} glossary terms, "
        f"{STATS['notebooks']} notebooks, {STATS['interview_qas']} Career Q&As, {STATS['quizzes']} quizzes."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
