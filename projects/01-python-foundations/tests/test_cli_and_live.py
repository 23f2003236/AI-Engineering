import json
import os
import sys
import urllib.request

import pytest

from atlas_textkit.__main__ import main
from atlas_textkit.chunking import chunk_text
from atlas_textkit.citations import format_citation, merge_citations, parse_citations
from atlas_textkit.tokens import context_budget, trim_to_budget


def test_cli_chunk_subcommand(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["atlas_textkit", "chunk", "--size", "40", "--overlap", "1", "One short. Two short. Three short."],
    )
    main()
    out = capsys.readouterr().out
    assert "[0]" in out
    assert "chunk(s)" in out


def test_cli_budget_subcommand(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "atlas_textkit",
            "budget",
            "--system",
            "Be concise.",
            "--question",
            "What is RRF?",
            "--max-context",
            "500",
            "Chunk alpha text",
            "Chunk beta text",
        ],
    )
    main()
    out = capsys.readouterr().out
    assert "used:" in out
    assert "headroom:" in out


def test_cli_missing_subcommand_exits(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["atlas_textkit"])
    with pytest.raises(SystemExit):
        main()


def test_chunk_edge_cases_and_overlap_zero():
    assert chunk_text("   \n\t  ", size=100) == []
    oversized = "Superlongsinglewordwithoutpunctuation"
    assert chunk_text(oversized, size=10, overlap=0) == [oversized]
    assert trim_to_budget(["aaaa", "bbbb"], max_tokens=0) == []
    assert context_budget("", [], "", max_context_tokens=100)["headroom"] == 92
    assert format_citation("doc_1", "c-0") == "[doc_1:c-0]"
    assert merge_citations([]) == []
    assert parse_citations("") == []


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_nim_textkit_smoke():
    api_key = os.environ["NVIDIA_API_KEY"]
    base_url = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
    model = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b")
    payload = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": "Reply in two short sentences citing [doc1:c0]."}],
            "max_tokens": 80,
            "temperature": 0.1,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    reply = body["choices"][0]["message"]["content"]
    chunks = chunk_text(reply, size=120, overlap=1)
    assert chunks
    report = context_budget("system", chunks, "question", max_context_tokens=2048)
    assert report["headroom"] > 0
