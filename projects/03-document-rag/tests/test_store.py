from __future__ import annotations

import pytest

from doc_rag.store import ChunkInput, SQLiteVectorStore, pack_vector, unpack_vector


def _chunk(chunk_id: str, seq: int, text: str, vec: list[float], metadata: dict | None = None) -> ChunkInput:
    return ChunkInput(
        chunk_id=chunk_id, seq=seq, text=text, start=0, end=len(text),
        metadata=metadata or {}, embedding=vec,
    )


def _save(store: SQLiteVectorStore, doc_id: str, content_hash: str, chunks: list[ChunkInput], metadata: dict | None = None):
    return store.save_document(
        doc_id=doc_id, source=f"{doc_id}.txt", title=f"Title {doc_id}",
        content_hash=content_hash, metadata=metadata or {}, chunks=chunks,
    )


def test_pack_unpack_roundtrip():
    assert unpack_vector(pack_vector([0.5, -1.25, 3.0])) == pytest.approx([0.5, -1.25, 3.0])


def test_save_search_and_metadata_filter():
    store = SQLiteVectorStore(":memory:")
    _save(
        store, "doc_a", "h1",
        [
            _chunk("doc_a:c0", 0, "sick leave 12 days", [1.0, 0.0], {"tenant_id": "acme"}),
            _chunk("doc_a:c1", 1, "flights economy class", [0.0, 1.0], {"tenant_id": "acme"}),
        ],
        metadata={"tenant_id": "acme"},
    )
    _save(
        store, "doc_b", "h2",
        [_chunk("doc_b:c0", 0, "sick leave policy beta", [1.0, 0.0], {"tenant_id": "beta"})],
        metadata={"tenant_id": "beta"},
    )

    hits = store.search([1.0, 0.0], k=5)
    assert [hit.chunk_id for hit in hits][:1] == ["doc_a:c0"]
    assert all(hits[i].score >= hits[i + 1].score for i in range(len(hits) - 1))

    acme_hits = store.search([1.0, 0.0], k=5, metadata_filter={"tenant_id": "acme"})
    assert {hit.doc_id for hit in acme_hits} == {"doc_a"}
    assert len(acme_hits) == 2

    beta_hits = store.search([1.0, 0.0], k=5, metadata_filter={"tenant_id": "beta"})
    assert [hit.chunk_id for hit in beta_hits] == ["doc_b:c0"]

    assert store.count_documents() == 2
    assert store.count_chunks() == 3
    store.close()


def test_update_increments_version_and_replaces_chunks():
    store = SQLiteVectorStore(":memory:")
    status, version = _save(store, "doc_a", "h1", [_chunk("doc_a:c0", 0, "old text", [1.0, 0.0])])
    assert (status, version) == ("created", 1)

    status, version = _save(
        store, "doc_a", "h2",
        [
            _chunk("doc_a:c0", 0, "new text one", [1.0, 0.0]),
            _chunk("doc_a:c1", 1, "new text two", [0.0, 1.0]),
        ],
    )
    assert (status, version) == ("updated", 2)
    doc = store.get_document("doc_a")
    assert doc is not None and doc.version == 2 and doc.content_hash == "h2" and doc.chunk_count == 2
    assert [chunk.text for chunk in store.get_chunks("doc_a")] == ["new text one", "new text two"]
    assert store.count_chunks() == 2
    store.close()


def test_delete_document_removes_chunks():
    store = SQLiteVectorStore(":memory:")
    _save(store, "doc_a", "h1", [_chunk("doc_a:c0", 0, "text", [1.0, 0.0])])
    assert store.delete_document("doc_a") is True
    assert store.delete_document("doc_a") is False
    assert store.get_document("doc_a") is None
    assert store.count_chunks() == 0
    assert store.list_documents() == []
    store.close()


def test_search_edge_cases():
    store = SQLiteVectorStore(":memory:")
    _save(store, "doc_a", "h1", [_chunk("doc_a:c0", 0, "text", [1.0, 0.0])])
    assert store.search([1.0, 0.0], k=0) == []
    assert store.search([1.0, 0.0], k=3) != []
    # zero query vector -> score 0
    hits = store.search([0.0, 0.0], k=3)
    assert hits[0].score == 0.0
    # unknown filter -> no hits
    assert store.search([1.0, 0.0], k=3, metadata_filter={"tenant_id": "nobody"}) == []
    store.close()


def test_sqlite_file_persists(tmp_path):
    db = tmp_path / "store.db"
    store = SQLiteVectorStore(str(db))
    _save(store, "doc_a", "h1", [_chunk("doc_a:c0", 0, "persisted text", [0.6, 0.8])])
    store.close()

    reopened = SQLiteVectorStore(str(db))
    assert reopened.get_document("doc_a").title == "Title doc_a"
    assert reopened.search([0.6, 0.8], k=1)[0].score == pytest.approx(1.0)
    reopened.close()
