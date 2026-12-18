"""Generate a clean single-column ATS-friendly AI Engineer resume template (.docx)."""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "downloads" / "ai-engineer-ats-resume-template.docx"


def _add_bottom_border(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "2")
    bottom.set(qn("w:color"), "1F2937")
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def _add_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(text.upper())
    run.bold = True
    run.font.size = Pt(10.5)
    run.font.name = "Calibri"
    run.font.color.rgb = RGBColor(17, 24, 39)
    _add_bottom_border(p)


def _add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    run.font.size = Pt(10)
    run.font.name = "Calibri"


def build_resume(out_path: Path = OUT) -> Path:
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.55)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)

    # Header (plain text, zero text boxes so ATS parsers extract 100% cleanly)
    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_p.paragraph_format.space_after = Pt(2)
    n_run = name_p.add_run("YOUR FULL NAME")
    n_run.bold = True
    n_run.font.size = Pt(18)
    n_run.font.name = "Calibri"

    contact_p = doc.add_paragraph()
    contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact_p.paragraph_format.space_after = Pt(6)
    c_run = contact_p.add_run(
        "City, India  |  +91-XXXXXXXXXX  |  email@example.com  |  github.com/yourhandle  |  linkedin.com/in/yourhandle"
    )
    c_run.font.size = Pt(9.5)
    c_run.font.name = "Calibri"

    _add_heading(doc, "Summary")
    sum_p = doc.add_paragraph()
    sum_p.paragraph_format.space_after = Pt(4)
    s_run = sum_p.add_run(
        "AI / Backend Engineer building production-shaped Python, FastAPI, Hybrid RAG, LangGraph, and MCP systems. "
        "Experienced in evaluation-driven development, sliding-window rate limiting, and test-verified deployments."
    )
    s_run.font.size = Pt(10)
    s_run.font.name = "Calibri"

    _add_heading(doc, "Technical Skills")
    skills = [
        "Languages & Backend: Python 3.12, SQL, FastAPI, Pydantic v2, AsyncIO, Uvicorn, httpx, Pytest",
        "AI, RAG & Orchestration: Hybrid BM25 + Dense RRF, MMR, LangChain 1.x, LangGraph 1.x, MCP 2.x, NVIDIA NIM",
        "Databases, Infra & Quality: PostgreSQL (pgvector), SQLite, Redis, Docker, GitHub Actions CI, Golden-Set Evals",
    ]
    for line in skills:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(line)
        r.font.size = Pt(10)
        r.font.name = "Calibri"

    _add_heading(doc, "Projects")
    proj1 = doc.add_paragraph()
    proj1.paragraph_format.space_after = Pt(2)
    r1 = proj1.add_run("Multi-Tenant AI Knowledge Assistant (FastAPI, Hybrid RAG, LangGraph, MCP 2.x)  |  github.com/yourhandle/capstone")
    r1.bold = True
    r1.font.size = Pt(10)
    r1.font.name = "Calibri"
    _add_bullet(doc, "Engineered constant-time X-API-Key auth, per-tenant sliding-window 429 rate limiting, and X-Request-ID latency middleware.")
    _add_bullet(doc, "Built tenant-isolated SQLite Hybrid RAG (Okapi BM25 + dense vectors + RRF k=60) with tenant-prefixed cache invalidation.")
    _add_bullet(doc, "Orchestrated retrieval, embedded MCP 2.x tool calls, and low-relevance refusal gates in LangGraph with offline /v1/eval checks.")

    proj2 = doc.add_paragraph()
    proj2.paragraph_format.space_before = Pt(4)
    proj2.paragraph_format.space_after = Pt(2)
    r2 = proj2.add_run("Production Hybrid RAG & Offline Evaluation Harness (Python, FastAPI, SQLite)  |  github.com/yourhandle/prod-rag")
    r2.bold = True
    r2.font.size = Pt(10)
    r2.font.name = "Calibri"
    _add_bullet(doc, "Implemented incremental snapshot sync using SHA-256 content hashes to skip re-embedding unchanged documents.")
    _add_bullet(doc, "Combined Okapi BM25, dense search, RRF fusion, lexical reranking, and MMR diversity selection behind FastAPI REST routes.")
    _add_bullet(doc, "Added a golden-set evaluation suite measuring hit@k, MRR, nDCG, term coverage, and unanswerable refusal accuracy.")

    proj3 = doc.add_paragraph()
    proj3.paragraph_format.space_before = Pt(4)
    proj3.paragraph_format.space_after = Pt(2)
    r3 = proj3.add_run("Stateful LangGraph Research Agent & Hardened MCP Server  |  github.com/yourhandle/agent-mcp")
    r3.bold = True
    r3.font.size = Pt(10)
    r3.font.name = "Calibri"
    _add_bullet(doc, "Designed cyclic LangGraph workflows with InMemorySaver checkpoints, retry/fallback degradation, and interrupt() HITL approvals.")
    _add_bullet(doc, "Hardened an MCP 2.x server with Path.resolve().relative_to() sandboxing, read-only SQL guards, and hmac.compare_digest scopes.")

    _add_heading(doc, "Experience / Internships (Or Hackathons & Open Source)")
    exp = doc.add_paragraph()
    exp.paragraph_format.space_after = Pt(2)
    rexp = exp.add_run("Software / AI Engineering Intern — Company Name  |  Month YYYY – Month YYYY  |  City")
    rexp.bold = True
    rexp.font.size = Pt(10)
    rexp.font.name = "Calibri"
    _add_bullet(doc, "Replace with your truthful internship/freelance/open-source contribution using Action + Tech + Measured Outcome.")

    _add_heading(doc, "Education")
    edu = doc.add_paragraph()
    edu.paragraph_format.space_after = Pt(2)
    redu = edu.add_run("B.Tech / B.E. in Computer Science (or Degree) — University Name  |  2022 – 2026  |  CGPA: X.X/10")
    redu.font.size = Pt(10)
    redu.font.name = "Calibri"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    return out_path


if __name__ == "__main__":
    p = build_resume()
    print(f"Generated {p} ({p.stat().st_size:,} bytes)")
