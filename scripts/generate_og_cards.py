"""Generate 1200x630 PNG social preview cards (main + per-Part) under docs/assets/."""
from __future__ import annotations

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ASSETS = DOCS / "assets"
OG_DIR = ASSETS / "og"

WIDTH, HEIGHT = 1200, 630
MAX_BYTES = 300_000

PART_LABELS: dict[str, tuple[str, str]] = {
    "computer-science": ("Part 01 — CS Foundations", "OS, Terminal, Bash, Regex, HTTP/DNS & Git"),
    "python": ("Part 02 — Python Engineering", "Zero to Async, Pydantic v2, Pytest & Interview 50"),
    "mathematics": ("Part 03 — Math & Info Theory", "Linear Algebra, Prob/Stats, Calculus & Entropy"),
    "machine-learning": ("Part 03 — ML & Data Toolkit", "NumPy, Pandas, Scikit-Learn & Core Algorithms"),
    "databases": ("Part 04 — Databases & SQL", "DBMS, 51 SQL Exercises, EXPLAIN, pgvector & Redis"),
    "deep-learning": ("Part 05 — Deep Learning & LLMs", "Neural Nets, BPE, Transformers, KV-Cache & MoE"),
    "generative-ai": ("Part 06 — Generative AI", "Prompting, Structured Outputs, Multimodal & Routing"),
    "nvidia-nim": ("Part 07 — NVIDIA API & NIM", "Hosted NIM Inference, Streaming & Local Fallback"),
    "fastapi": ("Part 08 — FastAPI Backends", "Async APIs, SQLAlchemy, JWT/OAuth2 & SSE Streams"),
    "rag": ("Part 09 — Production RAG", "Chunking, Hybrid BM25+Dense RRF, Reranking & Evals"),
    "langchain": ("Part 10 — LangChain 1.x", "LCEL, create_agent, @tool & Structured Output"),
    "langgraph": ("Part 11 — LangGraph 1.x", "StateGraph, Reducers, Checkpoints & HITL interrupt()"),
    "mcp": ("Part 12 — Model Context Protocol", "MCP 2.x Server, Client, Security & OAuth"),
    "agentic-ai": ("Part 13 — Agentic AI", "ReAct, Memory, Multi-Agent Coordination & Evals"),
    "production-ai": ("Part 14 — Production LLMOps", "Retries, Security, Guardrails & Cost Optimization"),
    "devops": ("Part 15 — DevOps & Cloud", "Docker, GitHub Actions CI, Cloud & Nginx SSE"),
    "dsa": ("Part 16 — DSA for AI Roles", "Complexity, Core Structures & Top 50 Interview Problems"),
    "system-design": ("Part 17 — AI System Design", "Capacity Drills & 17 Production Architecture Designs"),
    "projects": ("Part 18 — Industry Projects", "8 Test-Verified Codebases with Architecture Walkthroughs"),
    "interview-preparation": ("Part 19 — Career & Interview Hub", "Role Map, 120+ Q&As, STAR Stories, ATS Resume & Mock"),
    "local-llms": ("Part 20 — Open-Source & Local LLMs", "Hugging Face, Ollama, vLLM, GGUF/AWQ & VRAM Math"),
    "fine-tuning": ("Part 21 — Fine-Tuning & Alignment", "SFT Datasets, LoRA, QLoRA PEFT & DPO Alignment"),
    "evals": ("Part 22 — LLM Evals & CI Gates", "Golden Datasets, MRR/nDCG & LLM-as-Judge Rubrics"),
    "ai-frontends": ("Part 23 — AI Frontends & Demos", "Gradio, Streamlit, HF Spaces & Vanilla JS SSE Chat"),
    "cheatsheets": ("Atlas Cheatsheets Hub", "10 Printable One-Page Revision Sheets"),
    "garden": ("Digital Garden & TILs", "Engineering Notes, Reading List, Tools & Updates"),
    "contributing": ("Contributor & Style Guide", "Hinglish Standards & Verification Rules"),
}


def _load_font(candidates: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in candidates:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


FONT_BOLD = [
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
FONT_REG = [
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
FONT_MONO = [
    "C:/Windows/Fonts/consolab.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]


def _gradient_bg() -> Image.Image:
    # Fast 1D horizontal/vertical blend upscaled for smooth dark slate gradient without slow pixel loops
    grad = Image.new("RGB", (240, 126))
    px = grad.load()
    c1 = (7, 11, 18)     # #070b12
    c2 = (19, 34, 50)    # #132232
    c3 = (26, 56, 76)    # #1a384c
    for y in range(126):
        for x in range(240):
            t = (x / 239.0 * 0.65) + (y / 125.0 * 0.35)
            if t < 0.55:
                u = t / 0.55
                r = int(c1[0] + (c2[0] - c1[0]) * u)
                g = int(c1[1] + (c2[1] - c1[1]) * u)
                b = int(c1[2] + (c2[2] - c1[2]) * u)
            else:
                u = (t - 0.55) / 0.45
                r = int(c2[0] + (c3[0] - c2[0]) * u)
                g = int(c2[1] + (c3[1] - c2[1]) * u)
                b = int(c2[2] + (c3[2] - c2[2]) * u)
            px[x, y] = (r, g, b)
    return grad.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)


def _wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render_card(
    out_path: Path,
    *,
    title: str,
    tagline: str,
    eyebrow: str = "HINGLISH AI ENGINEERING BOOK",
    pills: tuple[str, ...] = ("First Principles", "8 Industry Projects", "Interview Ready"),
) -> int:
    img = _gradient_bg().convert("RGBA")
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)

    # Decorative geometric accents (top-right compass circles & bottom-left glow)
    odraw.ellipse((860, -90, 1260, 310), fill=(41, 182, 246, 26), outline=(56, 189, 248, 70), width=3)
    odraw.ellipse((930, -20, 1190, 240), outline=(52, 211, 153, 60), width=2)
    odraw.ellipse((-90, 410, 270, 770), fill=(52, 211, 153, 20))

    # Left accent stripe
    odraw.rounded_rectangle((54, 68, 64, 562), radius=5, fill=(56, 189, 248, 220))

    img = Image.alpha_composite(img, overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    f_eyebrow = _load_font(FONT_BOLD, 24)
    f_title = _load_font(FONT_BOLD, 64 if len(title) <= 24 else 52)
    f_tag = _load_font(FONT_REG, 32)
    f_pill = _load_font(FONT_BOLD, 22)
    f_url = _load_font(FONT_MONO, 24)

    x0 = 94
    # Eyebrow badge
    ew = int(draw.textlength(eyebrow, font=f_eyebrow)) + 36
    draw.rounded_rectangle((x0, 74, x0 + ew, 122), radius=10, fill=(14, 48, 72), outline=(56, 189, 248), width=2)
    draw.text((x0 + 18, 84), eyebrow, fill=(125, 211, 252), font=f_eyebrow)

    # Title (auto-wrapped cleanly)
    title_lines = _wrap_text(draw, title, f_title, 1020)[:2]
    y = 156
    for line in title_lines:
        draw.text((x0, y), line, fill=(255, 255, 255), font=f_title)
        y += 74 if len(title) <= 24 else 64

    # Tagline (auto-wrapped)
    tag_lines = _wrap_text(draw, tagline, f_tag, 1020)[:2]
    y += 14
    for line in tag_lines:
        draw.text((x0, y), line, fill=(203, 213, 225), font=f_tag)
        y += 44

    # Feature pills
    px = x0
    py = 442
    palette = [
        ((15, 52, 80), (56, 189, 248), (224, 242, 254)),
        ((12, 58, 52), (52, 211, 153), (209, 250, 229)),
        ((66, 48, 16), (251, 191, 36), (254, 243, 199)),
    ]
    for idx, label in enumerate(pills[:3]):
        fill_c, stroke_c, txt_c = palette[idx % len(palette)]
        pw = int(draw.textlength(label, font=f_pill)) + 40
        draw.rounded_rectangle((px, py, px + pw, py + 54), radius=12, fill=fill_c, outline=stroke_c, width=2)
        draw.text((px + 20, py + 13), label, fill=txt_c, font=f_pill)
        px += pw + 18

    # Site URL footer
    draw.text((x0, 534), "https://23f2003236.github.io/AI-Engineering/", fill=(148, 163, 184), font=f_url)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG", optimize=True)
    size = out_path.stat().st_size
    if size > MAX_BYTES:
        # Quantize cleanly to keep PNG lightweight under 300 KB
        img_q = img.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
        img_q.save(out_path, format="PNG", optimize=True)
        size = out_path.stat().st_size
    assert size <= MAX_BYTES, f"{out_path} exceeded {MAX_BYTES} bytes ({size})"
    return size


def main() -> None:
    main_size = render_card(
        ASSETS / "og-card.png",
        title="AI Engineering Atlas",
        tagline="Zero se Production-Grade AI Systems — RAG, Agents, FastAPI & Interviews",
        eyebrow="HINGLISH AI ENGINEERING BOOK",
        pills=("24 Parts · Hinglish", "8 Runnable Projects", "Quizzes & Flashcards"),
    )
    part_sizes: list[tuple[str, int]] = []
    for slug, (ptitle, ptag) in sorted(PART_LABELS.items()):
        sz = render_card(
            OG_DIR / f"{slug}.png",
            title=ptitle,
            tagline=ptag,
            eyebrow="AI ENGINEERING ATLAS · HINGLISH BOOK",
            pills=("Hinglish Deep Dive", "Code + Tests", "Interview Ready"),
        )
        part_sizes.append((slug, sz))
    print(f"Generated og-card.png ({main_size:,} B) + {len(part_sizes)} part OG PNGs under {OG_DIR}")


if __name__ == "__main__":
    main()
