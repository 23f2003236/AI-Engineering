"""Shared pytest fixtures. Adds src/ to sys.path so tests run without installing."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from doc_rag import HashingEmbedder, MockLLM, RAGPipeline, SQLiteVectorStore  # noqa: E402


@pytest.fixture
def pipeline():
    store = SQLiteVectorStore(":memory:")
    pipe = RAGPipeline(
        store,
        HashingEmbedder(dim=128),
        MockLLM(),
        chunk_size=220,
        overlap=40,
        top_k=3,
    )
    yield pipe
    store.close()


@pytest.fixture
def client(pipeline):
    from fastapi.testclient import TestClient

    from doc_rag.api import create_app

    return TestClient(create_app(pipeline=pipeline))
