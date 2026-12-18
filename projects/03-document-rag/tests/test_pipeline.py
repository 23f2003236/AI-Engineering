from __future__ import annotations

HR_DOC = (
    "Annual leave: Employees get 24 days of annual leave per year.\n"
    "Sick leave: Employees get 12 days of sick leave per year.\n"
    "Notice period: The notice period is 60 days for confirmed employees."
)
EXPENSE_DOC = (
    "Expense policy: Meals are reimbursed up to 1500 INR per day during business travel. "
    "Flights must be booked in economy class at least 7 days in advance."
)


def test_ingest_created_unchanged_and_updated(pipeline):
    first = pipeline.ingest_text("hr.md", HR_DOC, title="HR Policy")
    assert first.status == "created" and first.version == 1 and first.chunks >= 1

    again = pipeline.ingest_text("hr.md", HR_DOC, title="HR Policy")
    assert again.status == "unchanged" and again.version == 1

    updated_text = HR_DOC.replace("12 days", "15 days")
    updated = pipeline.ingest_text("hr.md", updated_text, title="HR Policy")
    assert updated.status == "updated" and updated.version == 2
    assert pipeline.store.count_documents() == 1


def test_ask_returns_grounded_answer_with_citation(pipeline):
    pipeline.ingest_text("hr.md", HR_DOC, title="HR Policy")
    answer = pipeline.ask("How many days of sick leave do employees get?")
    assert answer.grounded is True
    assert answer.mocked is True
    assert "12" in answer.answer and "[1]" in answer.answer
    assert answer.citations and answer.citations[0].source == "hr.md"
    assert "12 days of sick leave" in answer.citations[0].snippet
    assert answer.retrieved >= 1
    assert answer.latency_ms >= 0


def test_ask_without_relevant_context_refuses(pipeline):
    pipeline.ingest_text("hr.md", HR_DOC, title="HR Policy")
    answer = pipeline.ask("What is the capital of Mars?")
    assert answer.grounded is False
    assert answer.citations == []
    assert "could not find" in answer.answer.lower()
    assert answer.retrieved == 0


def test_tenant_isolation(pipeline):
    pipeline.ingest_text("hr.md", HR_DOC, title="HR Policy", tenant_id="acme")
    pipeline.ingest_text("expense.md", EXPENSE_DOC, title="Expenses", tenant_id="beta")

    acme = pipeline.ask("What is the meal reimbursement limit?", tenant_id="acme")
    assert acme.grounded is False  # acme must not see beta's document

    beta = pipeline.ask("What is the meal reimbursement limit?", tenant_id="beta")
    assert beta.grounded is True
    assert "1500" in beta.answer

    assert len(pipeline.list_documents(tenant_id="acme")) == 1
    assert pipeline.list_documents(tenant_id="beta")[0].source == "expense.md"


def test_metadata_filter_on_ingest(pipeline):
    pipeline.ingest_text("hr.md", HR_DOC, metadata={"department": "hr"})
    pipeline.ingest_text("fin.md", EXPENSE_DOC, metadata={"department": "finance"})
    only_fin = pipeline.ask("What is the meal reimbursement limit?", metadata_filter={"department": "finance"})
    assert only_fin.grounded and "1500" in only_fin.answer
    only_hr = pipeline.ask("What is the meal reimbursement limit?", metadata_filter={"department": "hr"})
    assert only_hr.grounded is False


def test_delete_and_stats(pipeline):
    result = pipeline.ingest_text("hr.md", HR_DOC)
    assert pipeline.stats()["documents"] == 1
    assert pipeline.delete_document(result.doc_id) is True
    assert pipeline.delete_document(result.doc_id) is False
    assert pipeline.stats()["documents"] == 0
    assert pipeline.ask("How many sick leave days?").grounded is False


def test_empty_question_and_empty_document_raise(pipeline):
    with pytest.raises(ValueError):
        pipeline.ask("   ")
    with pytest.raises(ValueError):
        pipeline.ingest_text("empty.txt", "   \n  ")


def test_ingest_file_and_directory(pipeline, tmp_path):
    (tmp_path / "hr.md").write_text("# HR Policy\n\n" + HR_DOC, encoding="utf-8")
    (tmp_path / "expense.txt").write_text(EXPENSE_DOC, encoding="utf-8")
    (tmp_path / "ignored.bin").write_bytes(b"\x00\x01\x02")

    results = pipeline.ingest_directory(tmp_path)
    assert {result.source for result in results} == {"hr.md", "expense.txt"}
    assert {result.status for result in results} == {"created"}

    answer = pipeline.ask("What is the notice period for confirmed employees?")
    assert answer.grounded and "60" in answer.answer


import pytest  # noqa: E402  (kept at bottom so fixtures read naturally above)
