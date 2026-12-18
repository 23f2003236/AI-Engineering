from pathlib import Path

from fastapi.testclient import TestClient

from prod_rag.api import create_app
from prod_rag.config import Settings
from prod_rag.eval import GoldenItem, hit_at_k, load_golden_set, ndcg_at_k, reciprocal_rank, run_evaluation, term_coverage
from prod_rag.pipeline import build_pipeline


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_eval_metrics_and_golden_set_on_sample_docs(tmp_path: Path):
    assert hit_at_k(["a.md"], ["b.md", "a.md"], 2) is True
    assert reciprocal_rank(["a.md"], ["b.md", "a.md"], 2) == 0.5
    assert ndcg_at_k(["a.md"], ["a.md", "b.md"], 2) == 1.0
    assert term_coverage(["alpha", "beta"], "Alpha is here") == 0.5

    settings = Settings(
        mock=True,
        db_path=str(tmp_path / "eval.db"),
        golden_path=str(PROJECT_ROOT / "data" / "golden_set.json"),
    )
    pipe = build_pipeline(settings)
    outcomes = pipe.ingest_directory(PROJECT_ROOT / "sample_docs")
    assert len(outcomes) == 6

    items = load_golden_set(settings.golden_path)
    report = run_evaluation(pipe, items, k=4)
    agg = report.aggregate()
    assert agg["questions"] == len(items)
    assert agg["hit_rate"] >= 0.85
    assert agg["refusal_accuracy"] == 1.0
    assert "hit@4=" in report.format_table()


def test_fastapi_endpoints_end_to_end(tmp_path: Path):
    golden_items = [
        GoldenItem(
            question="Which queue do ingestion workers consume from?",
            expected_sources=["ingestion.md"],
            expected_terms=["ingest-jobs"],
        ),
        GoldenItem(
            question="What is the Berlin office holiday schedule?",
            expect_refusal=True,
        ),
    ]
    settings = Settings(
        mock=True,
        db_path=str(tmp_path / "api.db"),
        golden_path=str(PROJECT_ROOT / "data" / "golden_set.json"),
    )
    app = create_app(settings=settings, golden_items=golden_items)
    client = TestClient(app)

    assert client.get("/healthz").status_code == 200

    ingest_res = client.post(
        "/v1/ingest",
        json={
            "documents": [
                {
                    "source": "ingestion.md",
                    "text": "# Ingestion\nIngestion workers consume from the ingest-jobs queue and retry 3 times.",
                    "metadata": {"domain": "ops"},
                }
            ]
        },
    )
    assert ingest_res.status_code == 200
    assert ingest_res.json()["counts"]["created"] == 1

    upload_res = client.post(
        "/v1/documents/upload",
        files={"file": ("notes.txt", b"Fallback provider is atlas-fallback.", "text/plain")},
    )
    assert upload_res.status_code == 200
    doc_id = upload_res.json()["doc_id"]

    docs_res = client.get("/v1/documents")
    assert docs_res.status_code == 200
    assert len(docs_res.json()) == 2

    search_res = client.post(
        "/v1/search",
        json={"query": "ingest-jobs queue", "k": 3, "mode": "hybrid", "mmr": True},
    )
    assert search_res.status_code == 200
    assert search_res.json()["results"][0]["source"] == "ingestion.md"

    ask1 = client.post("/v1/ask", json={"question": "Which queue do ingestion workers consume from?"})
    assert ask1.status_code == 200
    assert ask1.json()["grounded"] is True
    assert ask1.json()["cached"] is False

    ask2 = client.post("/v1/ask", json={"question": "Which queue do ingestion workers consume from?"})
    assert ask2.status_code == 200
    assert ask2.json()["cached"] is True

    eval_res = client.post("/v1/eval", json={"k": 3})
    assert eval_res.status_code == 200
    assert eval_res.json()["metrics"]["hit_rate"] == 1.0
    assert eval_res.json()["metrics"]["refusal_accuracy"] == 1.0

    del_res = client.delete(f"/v1/documents/{doc_id}")
    assert del_res.status_code == 204
    assert client.delete(f"/v1/documents/{doc_id}").status_code == 404

    stats_res = client.get("/v1/stats")
    assert stats_res.status_code == 200
    assert stats_res.json()["documents"] == 1
