from __future__ import annotations

HR_DOC = (
    "Annual leave: Employees get 24 days of annual leave per year.\n"
    "Sick leave: Employees get 12 days of sick leave per year."
)
ACME = {"X-Tenant-Id": "acme"}


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok" and body["documents"] == 0
    assert body["embedder"].startswith("hashing")


def test_ingest_list_ask_and_delete_flow(client):
    created = client.post(
        "/v1/documents",
        json={"source": "hr.md", "text": HR_DOC, "title": "HR Policy"},
        headers=ACME,
    )
    assert created.status_code == 200
    body = created.json()
    assert body["status"] == "created" and body["chunks"] >= 1
    doc_id = body["doc_id"]

    listed = client.get("/v1/documents", headers=ACME).json()
    assert [doc["doc_id"] for doc in listed] == [doc_id]

    asked = client.post(
        "/v1/ask",
        json={"question": "How many days of sick leave do employees get?"},
        headers=ACME,
    )
    assert asked.status_code == 200
    answer = asked.json()
    assert answer["grounded"] is True
    assert "12" in answer["answer"]
    assert answer["citations"] and answer["citations"][0]["source"] == "hr.md"
    assert answer["mocked"] is True


def test_tenant_header_isolates_documents(client):
    client.post("/v1/documents", json={"source": "hr.md", "text": HR_DOC}, headers=ACME)

    public_ask = client.post("/v1/ask", json={"question": "How many days of sick leave?"})
    assert public_ask.status_code == 200
    assert public_ask.json()["grounded"] is False

    acme_ask = client.post("/v1/ask", json={"question": "How many days of sick leave?"}, headers=ACME)
    assert acme_ask.json()["grounded"] is True

    assert client.get("/v1/documents").json() == []
    assert len(client.get("/v1/documents", headers=ACME).json()) == 1


def test_upload_file_and_title_override(client):
    markdown = b"# Expense Policy\n\nMeals are reimbursed up to 1500 INR per day during business travel."
    response = client.post(
        "/v1/documents/upload",
        files={"file": ("expense.md", markdown, "text/markdown")},
        headers=ACME,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Expense Policy"

    asked = client.post("/v1/ask", json={"question": "What is the meal reimbursement limit?"}, headers=ACME)
    assert "1500" in asked.json()["answer"]


def test_upload_rejects_unsupported_and_empty(client):
    bad = client.post(
        "/v1/documents/upload",
        files={"file": ("archive.zip", b"PK\x03\x04", "application/zip")},
        headers=ACME,
    )
    assert bad.status_code == 415
    empty = client.post(
        "/v1/documents/upload",
        files={"file": ("empty.txt", b"", "text/plain")},
        headers=ACME,
    )
    assert empty.status_code == 422


def test_delete_is_tenant_scoped(client):
    created = client.post("/v1/documents", json={"source": "hr.md", "text": HR_DOC}, headers=ACME).json()
    doc_id = created["doc_id"]

    other = client.delete(f"/v1/documents/{doc_id}", headers={"X-Tenant-Id": "beta"})
    assert other.status_code == 404

    deleted = client.delete(f"/v1/documents/{doc_id}", headers=ACME)
    assert deleted.status_code == 204
    assert client.delete(f"/v1/documents/{doc_id}", headers=ACME).status_code == 404

    asked = client.post("/v1/ask", json={"question": "How many days of sick leave?"}, headers=ACME)
    assert asked.json()["grounded"] is False


def test_invalid_inputs_return_4xx(client):
    assert client.get("/healthz", headers={"X-Tenant-Id": "Bad Tenant!"}).status_code == 200  # healthz has no tenant dep
    assert client.post("/v1/ask", json={"question": "hi"}, headers={"X-Tenant-Id": "Bad Tenant!"}).status_code == 400
    assert client.post("/v1/ask", json={"question": ""}, headers=ACME).status_code == 422
    assert client.post("/v1/documents", json={"source": "", "text": "x"}, headers=ACME).status_code == 422
    assert client.post("/v1/documents", json={"source": "a.txt", "text": "   "}, headers=ACME).status_code == 422
