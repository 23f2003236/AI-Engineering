import os
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from prod_rag.api import create_app
from prod_rag.cli import main as cli_main
from prod_rag.config import ConfigError, Settings
from prod_rag.embeddings import HashingEmbedder, NvidiaEmbedder
from prod_rag.errors import AuthError, ProviderTimeoutError, RateLimitError, UpstreamError
from prod_rag.ingest import UnsupportedFileType, parse_bytes
from prod_rag.llm import MockLLM, NvidiaChatLLM
from prod_rag.pipeline import ProductionRAG, build_pipeline
from prod_rag.store import SQLiteStore


def test_parse_bytes_html_csv_json_and_errors():
    title, html_txt, _ = parse_bytes("doc.html", b"<html><title>Guide</title><script>bad()</script><body><p>Hello RAG</p></body></html>")
    assert title == "Guide"
    assert "Hello RAG" in html_txt
    assert "bad()" not in html_txt

    _, csv_txt, _ = parse_bytes("svc.csv", b"name,sla\ngateway,99.9\n")
    assert "name: gateway" in csv_txt

    _, json_txt, _ = parse_bytes("items.json", b'[{"k": "v"}]')
    assert '"k": "v"' in json_txt

    with pytest.raises(UnsupportedFileType):
        parse_bytes("malware.exe", b"MZ")
    with pytest.raises(ValueError):
        parse_bytes("bad.txt", b"\xff\xfe\x00")


def test_pipeline_empty_index_and_malformed_inputs(tmp_path: Path):
    pipe = ProductionRAG(SQLiteStore(tmp_path / "p.db"), HashingEmbedder(), MockLLM())
    refusal = pipe.ask("Anything on empty index?")
    assert refusal.grounded is False
    assert refusal.refused_reason == "no_context"

    for bad_fn in (
        lambda: pipe.ingest_text("a.txt", "   "),
        lambda: pipe.ingest_text("  ", "valid content"),
        lambda: pipe.search("   "),
        lambda: pipe.ask("   "),
        lambda: pipe.sync([("only-one",)]),
        lambda: pipe.sync([{"source": "x.txt"}]),
        lambda: pipe.sync([123]),
        lambda: pipe.sync([("dup.txt", "one"), ("dup.txt", "two")]),
    ):
        with pytest.raises((ValueError, TypeError)):
            bad_fn()

    with pytest.raises(ValueError):
        ProductionRAG(SQLiteStore(":memory:"), HashingEmbedder(), MockLLM(), top_k=0)
    with pytest.raises(ValueError):
        ProductionRAG(SQLiteStore(":memory:"), HashingEmbedder(), MockLLM(), top_k=5, candidate_k=2)
    with pytest.raises(ValueError):
        ProductionRAG(SQLiteStore(":memory:"), HashingEmbedder(), MockLLM(), min_relevance=1.5)
    pipe.store.close()


def test_api_malformed_uploads_and_prune_sync(tmp_path: Path):
    app = create_app(settings=Settings(mock=True, db_path=str(tmp_path / "api2.db")))
    client = TestClient(app)

    assert client.post("/v1/documents/upload", files={"file": ("empty.txt", b"", "text/plain")}).status_code == 422
    assert client.post("/v1/documents/upload", files={"file": ("bad.exe", b"abc", "application/octet-stream")}).status_code == 415
    assert client.post("/v1/documents/upload", files={"file": ("big.txt", b"a" * (5 * 1024 * 1024 + 5), "text/plain")}).status_code == 413
    assert client.post("/v1/ingest", json={"documents": [{"source": "   ", "text": "hi"}]}).status_code == 422
    assert client.post("/v1/search", json={"query": "   "}).status_code == 422
    assert client.post("/v1/ask", json={"question": "   "}).status_code == 422

    # Prune sync via /v1/ingest
    client.post("/v1/ingest", json={"documents": [{"source": "a.md", "text": "Alpha text"}, {"source": "b.md", "text": "Beta text"}]})
    pruned = client.post("/v1/ingest", json={"prune": True, "documents": [{"source": "a.md", "text": "Alpha text"}]})
    assert pruned.status_code == 200
    assert pruned.json()["deleted"] == ["b.md"]
    app.state.pipeline.store.close()


def test_nvidia_clients_mock_transport_and_errors():
    def emb_handler(request: httpx.Request) -> httpx.Response:
        body = request.content.decode()
        if "auth" in body:
            return httpx.Response(401)
        if "rate" in body:
            return httpx.Response(429, headers={"Retry-After": "4"})
        if "badjson" in body:
            return httpx.Response(200, json={"unexpected": []})
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [3.0, 4.0]}]})

    emb = NvidiaEmbedder("k", "https://mock.local/v1", "m", transport=httpx.MockTransport(emb_handler))
    assert emb.embed_documents([]) == []
    vecs = emb.embed_documents(["hello"])
    assert vecs[0] == pytest.approx([0.6, 0.8])
    with pytest.raises(AuthError):
        emb.embed_query("auth")
    with pytest.raises(RateLimitError):
        emb.embed_query("rate")
    with pytest.raises(UpstreamError):
        emb.embed_query("badjson")

    def llm_handler(request: httpx.Request) -> httpx.Response:
        body = request.content.decode()
        if "auth" in body:
            return httpx.Response(403)
        if "timeout" in body:
            raise httpx.ReadTimeout("slow")
        return httpx.Response(200, json={"choices": [{"message": {"content": "Grounded [1]"}}], "usage": {"total_tokens": 5}})

    llm = NvidiaChatLLM("k", "https://mock.local/v1", "m", transport=httpx.MockTransport(llm_handler))
    assert llm.generate([{"role": "user", "content": "ok"}]).text == "Grounded [1]"
    with pytest.raises(AuthError):
        llm.generate([{"role": "user", "content": "auth"}])
    with pytest.raises(ProviderTimeoutError):
        llm.generate([{"role": "user", "content": "timeout"}])


def test_cli_subcommands_and_config_errors(tmp_path: Path, monkeypatch, capsys):
    project_root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("ATLAS_MOCK", "1")
    monkeypatch.setenv("ATLAS_DB_PATH", str(tmp_path / "cli_prod.db"))
    monkeypatch.setenv("ATLAS_GOLDEN_PATH", str(project_root / "data" / "golden_set.json"))

    assert cli_main(["ingest", str(project_root / "sample_docs")]) == 0
    assert cli_main(["search", "circuit breaker", "--mode", "hybrid", "--mmr"]) == 0
    assert cli_main(["ask", "When does the gateway circuit breaker open?"]) == 0
    assert cli_main(["eval", "--golden", str(project_root / "data" / "golden_set.json")]) == 0
    assert cli_main(["stats"]) == 0

    monkeypatch.setenv("ATLAS_MOCK", "0")
    monkeypatch.delenv("NVIDIA_API_KEY", raising=False)
    assert cli_main(["stats"]) == 2
    monkeypatch.setenv("ATLAS_TOP_K", "notanint")
    with pytest.raises(ConfigError):
        Settings.from_env()


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_production_rag_smoke(tmp_path: Path):
    settings = Settings(
        mock=False,
        db_path=str(tmp_path / "live_prod.db"),
        nvidia_api_key=os.environ["NVIDIA_API_KEY"],
        nvidia_base_url=os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        nvidia_model=os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b"),
        nvidia_embed_model=os.getenv("NVIDIA_EMBED_MODEL", "nvidia/nemotron-3.5-embed-1b"),
    )
    pipe = build_pipeline(settings)
    try:
        pipe.ingest_text("runbook.md", "Hybrid RAG combines Okapi BM25 and dense vectors via Reciprocal Rank Fusion k=60.")
        ans = pipe.ask("How does Hybrid RAG combine BM25 and dense vectors?")
        assert ans.grounded is True
        assert ans.mocked is False
        assert ans.citations
    finally:
        pipe.store.close()
