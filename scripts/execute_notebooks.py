"""Execute non-secret Jupyter notebooks via nbconvert, export clean self-contained HTML previews, and strip outputs.

Usage:
  python scripts/execute_notebooks.py
"""
from __future__ import annotations

import html
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"
HTML_DIR = ROOT / "docs" / "assets" / "notebooks"

HTML_SHELL = """<!doctype html>
<html lang="en-IN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — Executed Notebook Preview</title>
  <style>
    :root {{ color-scheme: dark light; }}
    body {{
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      max-width: 960px; margin: 2rem auto; padding: 0 1.25rem;
      background: #0b1120; color: #e2e8f0; line-height: 1.6;
    }}
    a {{ color: #38bdf8; }}
    .atlas-nb-bar {{
      display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center;
      padding: 0.75rem 1rem; border-radius: 10px; margin-bottom: 1.5rem;
      background: #111827; border: 1px solid #1e293b; font-size: 0.92rem;
    }}
    .jp-Cell {{ margin-bottom: 1.25rem; }}
    .jp-InputArea pre, .jp-OutputArea pre, pre {{
      background: #0f172a; border: 1px solid #1e293b; border-radius: 8px;
      padding: 0.85rem 1rem; overflow-x: auto; font-size: 0.88rem;
      color: #e2e8f0;
    }}
    .jp-OutputArea pre {{ border-left: 3px solid #34d399; background: #09131d; }}
    .jp-InputPrompt, .jp-OutputPrompt {{
      font-family: ui-monospace, SFMono-Regular, monospace; font-size: 0.78rem; color: #94a3b8;
    }}
    table {{ border-collapse: collapse; width: 100%; margin: 0.75rem 0; font-size: 0.9rem; }}
    th, td {{ border: 1px solid #334155; padding: 0.4rem 0.65rem; text-align: left; }}
    th {{ background: #1e293b; }}
    code {{ background: #1e293b; padding: 0.1rem 0.35rem; border-radius: 4px; font-size: 0.88em; }}
    pre code {{ background: transparent; padding: 0; }}
    blockquote {{ border-left: 3px solid #38bdf8; padding-left: 0.9rem; color: #cbd5e1; margin-left: 0; }}
  </style>
</head>
<body>
  <div class="atlas-nb-bar">
    <strong>AI Engineering Atlas — Executed Notebook Preview</strong>
    <span>(Static HTML export from CI; zero-secret offline run)</span>
    <a href="{colab_url}" target="_blank" rel="noopener">Open in Google Colab</a>
    <a href="../../">Back to Atlas Home</a>
  </div>
  {body}
</body>
</html>
"""


def main() -> int:
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    notebooks = sorted(NB_DIR.glob("*.ipynb"))
    if not notebooks:
        print("No notebooks found in notebooks/", file=sys.stderr)
        return 1

    has_secret = bool(os.environ.get("NVIDIA_API_KEY", "").strip())
    executed = 0
    skipped = 0
    failed = 0

    with tempfile.TemporaryDirectory() as tmp_dir:
        for nb_path in notebooks:
            data = json.loads(nb_path.read_text(encoding="utf-8"))
            req_secret = bool(data.get("metadata", {}).get("atlas", {}).get("requires_secrets", False))
            colab_url = f"https://colab.research.google.com/github/23f2003236/AI-Engineering/blob/main/notebooks/{nb_path.name}"
            if req_secret and not has_secret:
                print(f"[SKIP] {nb_path.name}: requires_secrets=True and NVIDIA_API_KEY not set", flush=True)
                placeholder = HTML_DIR / f"{nb_path.stem}.html"
                body = (
                    f"<h1>{html.escape(nb_path.name)}</h1>"
                    "<p>Skipped automated execution in CI (requires live API secret). "
                    "Open in Google Colab to execute with your NVIDIA_API_KEY.</p>"
                )
                placeholder.write_text(
                    HTML_SHELL.format(title=html.escape(nb_path.stem), colab_url=colab_url, body=body),
                    encoding="utf-8",
                )
                skipped += 1
                continue

            cmd = [
                sys.executable,
                "-m",
                "nbconvert",
                "--to",
                "html",
                "--template",
                "basic",
                "--execute",
                "--ExecutePreprocessor.timeout=120",
                "--output-dir",
                tmp_dir,
                str(nb_path),
            ]
            res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
            if res.returncode != 0:
                print(f"[FAIL] {nb_path.name}:\n{res.stderr}", file=sys.stderr, flush=True)
                failed += 1
                continue

            raw_body_file = Path(tmp_dir) / f"{nb_path.stem}.html"
            raw_body = raw_body_file.read_text(encoding="utf-8")
            # Strip Colab remote badge <img> src so preview stays offline-friendly text link
            html_out = HTML_DIR / f"{nb_path.stem}.html"
            wrapped = HTML_SHELL.format(
                title=html.escape(nb_path.stem),
                colab_url=colab_url,
                body=raw_body,
            )
            html_out.write_text(wrapped, encoding="utf-8")
            kb = html_out.stat().st_size / 1024
            print(f"[PASS] {nb_path.name} -> docs/assets/notebooks/{nb_path.stem}.html ({kb:.1f} KB)", flush=True)
            executed += 1

    strip_cmd = [sys.executable, "-m", "nbstripout", *[str(p) for p in notebooks]]
    sres = subprocess.run(strip_cmd, cwd=str(ROOT), capture_output=True, text=True)
    if sres.returncode != 0:
        print(f"nbstripout error: {sres.stderr}", file=sys.stderr)
        return 1

    print(f"Summary: executed={executed}, skipped={skipped}, failed={failed}, total={len(notebooks)}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
