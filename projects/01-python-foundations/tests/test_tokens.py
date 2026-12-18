from atlas_textkit.tokens import context_budget, estimate_tokens, trim_to_budget


def test_estimate_bounds():
    assert estimate_tokens("") == 0
    assert estimate_tokens("word") == 1
    # ~4 chars per token
    assert 9 <= estimate_tokens("a" * 40) <= 11


def test_budget_headroom():
    report = context_budget("sys", ["chunk " * 100], "q?", max_context_tokens=8000)
    assert report["headroom"] > 0
    # used = chunks + system + question + history(0) + overhead 4 * (2 + n_chunks)
    assert report["used"] == report["chunks"] + report["system"] + report["question"] + 12


def test_budget_overflow_headroom_zero():
    big_chunks = ["x" * 4000] * 10  # ~1000 tokens each
    report = context_budget("", big_chunks, "q", max_context_tokens=5000)
    assert report["headroom"] == 0


def test_trim_keeps_order_and_prefix():
    chunks = ["a" * 40, "b" * 40, "c" * 40]  # ~10 tokens each
    kept = trim_to_budget(chunks, max_tokens=25)  # 2 fit (20), 3rd would be 30
    assert kept == chunks[:2]


def test_trim_empty():
    assert trim_to_budget([], 100) == []
