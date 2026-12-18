import os
from pathlib import Path

import pytest

from doc_rag.cli import main as cli_main
from doc_rag.embeddings import NvidiaEmbedder
from doc_rag.llm import NvidiaChatLLM
from doc_rag.pipeline import RAGPipeline
from doc_rag.store import SQLiteVectorStore


def test_cli_ingest_ask_list_stats_and_delete(tmp_path: Path, monkeypatch, capsys):
    db = tmp_path / "cli_doc.db"
    sample = tmp_path / "policy.md"
    sample.write_text("# Leave Policy\nEmployees receive 12 days of paid sick leave.", encoding="utf-8")
    monkeypatch.setenv("ATLAS_MOCK", "1")
    monkeypatch.setenv("ATLAS_DB_PATH", str(db))

    assert cli_main(["ingest", str(sample)]) == 0
    assert cli_main(["list"]) == 0
    assert cli_main(["ask", "How many days of sick leave?"]) == 0
    assert cli_main(["stats"]) == 0
    out = capsys.readouterr().out
    assert "sick leave" in out.lower()


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("NVIDIA_API_KEY"), reason="NVIDIA_API_KEY not set")
def test_live_doc_rag_nvidia_smoke(tmp_path: Path):
    api_key = os.environ["NVIDIA_API_KEY"]
    base_url = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
    chat_model = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-bolt-e4b")
    embed_model = os.getenv("NVIDIA_EMBED_MODEL", "nvidia/nemotron-3.5-embed-1b")

    store = SQLiteVectorStore(str(tmp_path / "live_doc.db"))
    try:
        pipe = RAGPipeline(
            store,
            NvidiaEmbedder(api_key=api_key, base_url=base_url, model=embed_model),
            NvidiaChatLLM(api_key=api_key, base_url=base_url, model=chat_model, max_tokens=64),
        )
        pipe.ingest_text("guide.md", "Atlas gateway enforces sliding-window rate limits per tenant.")
        ans = pipe.ask("How does Atlas gateway enforce rate limits?")
        assert ans.grounded is True
        assert ans.mocked is False
        assert ans.citations
    finally:
        store.close()
