---
title: Python Engineering
---

# Python Engineering — venv, pyproject, pytest, Logging aur Code Quality

## 1. Introduction

Python "chal jaana" aur **professionally manage hona** — dono alag skills hain. Interview me
sirf algorithms nahi poochte; "tumhare project ki structure kya thi, tests kaise likhe,
dependencies kaise pin ki" — yeh bhi poochte hain. Is chapter me script-writer se
engineer banne ka transition hota hai.

## 2. Why does this exist?

Bina virtual environments ke: tumhari app package ka version A use karti hai, doosri app
version B — system Python me dono ek saath nahi reh sakte. Bina tests ke: har refactor me
regression. Bina logging ke: production me andhere me debugging. Yeh tools chaos ko
engineering me convert karte hain.

## 3. Learning objectives

- Virtual environments + pip — sahi workflow
- Modern project structure + `pyproject.toml`
- pytest: tests, fixtures, parametrize, mocking
- `logging` module — structured, level-wise logging
- Debugging (breakpoints, `pdb`, IDE) aur profiling basics
- Code organisation, clean code, linting/formatting (ruff), static types (mypy)

## 4. Prerequisites

[Advanced Python](advanced-python.md) — decorators/exceptions, kyunki testing inhi pe banti hai.

## 5. Conceptual explanation

### Virtual environments aur pip

venv = ek isolated folder jisme apna Python interpreter + site-packages hai:

=== "Windows PowerShell"

    ```powershell
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install requests
    pip freeze > requirements.txt
    ```

=== "Linux / Bash"

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    pip install requests
    pip freeze > requirements.txt
    ```

Deactivate karne ke liye sirf `deactivate`. **Golden rules:** (1) har project apna venv;
(2) venv folder kabhi git me nahi (`.gitignore` me already hai); (3) dependencies file me
pinned — `fastapi==0.115.0` style, taaki build reproducible ho.

### Project structure aur pyproject.toml

Modern standard (pep 517/518/621):

```text
my-project/
├── pyproject.toml
├── requirements.txt        # apps ke liye; libraries ke liye pyproject dependencies
├── src/
│   └── mypkg/
│       ├── __init__.py
│       ├── config.py
│       ├── llm/
│       │   ├── client.py
│       │   └── streaming.py
│       └── utils.py
└── tests/
    ├── test_client.py
    └── conftest.py
```

`pyproject.toml` me metadata + tool configs (ruff, pytest, mypy) sab ek jagah. `src/` layout
ka benefit: tests installed package ke khilaf chalte hain, not the local folder — imports
hamesha real deployment jaise behave karte hain.

### pytest — testing ka de-facto standard

```python
# tests/test_chunker.py
import pytest
from mypkg.chunking import split_text, chunk_text

def test_split_respects_sentence_boundary():
    text = "RAG is powerful. LLMs need context!"
    parts = split_text(text)
    assert len(parts) == 2

def test_chunk_overlap_contains_boundary():
    text = "word " * 60                      # ~300 chars
    chunks = chunk_text(text, size=100, overlap=20)
    # consecutive chunks must share the overlap region
    assert chunks[0][-20:] == chunks[1][:20]

@pytest.mark.parametrize("size,overlap,expected_min", [(100, 20, 6), (50, 10, 11)])
def test_chunk_count_scales(size, overlap, expected_min):
    text = "word " * 100
    assert len(chunk_text(text, size=size, overlap=overlap)) >= expected_min
```

**Fixtures** — reusable test setup:

```python
import pytest

@pytest.fixture
def sample_document():
    return {"doc_id": "d1", "text": "RAG retrieval + generation", "meta": {"pages": 2}}

def test_document_has_text(sample_document):
    assert len(sample_document["text"]) > 0
```

**Mocking** — external dependencies (LLM API!) ko fake karna:

```python
from unittest.mock import patch

def test_generate_uses_model(monkeypatch):
    calls = []
    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append(url)
        class FakeResp:
            status_code = 200
            def json(self):
                return {"choices": [{"message": {"content": "mock answer"}}]}
        return FakeResp()

    monkeypatch.setattr("mypkg.llm.client.requests.post", fake_post)
    result = mypkg.llm.client.generate("hi")
    assert result == "mock answer"
    assert "chat/completions" in calls[0]
```

Mocked tests fast hain, free hain, deterministic hain — CI me yehi chalate hain (real API
keys CI me nahi hoti). **Testing pyramid:** unit tests (fast, many) → integration (DB/API
mock server) → e2e (few, real).

### Logging — print() se aage

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s",
)
logger = logging.getLogger(__name__)

logger.info("Chat request received", extra={"request_id": "abc-123"})
logger.warning("Rate limit close to threshold", extra={"request_id": "abc-123"})
try:
    risky_call()
except LLMRateLimitError:
    logger.exception("LLM call failed after retries")   # traceback automatically!
```

Levels: DEBUG < INFO < WARNING < ERROR < CRITICAL. Production me INFO default; debug issues
me DEBUG. `logger.exception()` exception handler ke andar traceback ke saath log karta hai —
`print(str(e))` ki jagah yeh use karo. **Secrets kabhi log nahi** — api keys, tokens mask karo.

### Debugging aur profiling

- **IDE breakpoints** — sabse fast for local dev.
- **`breakpoint()`** — stdlib built-in (pdb): code me daalo, execution rukti hai, `n` next,
  `s` step, `c` continue, `p var` print, `q` quit.
- **`python -X dev app.py`** — dev mode: extra warnings.
- **Profiling:** `time.perf_counter()` manual timing; `cProfile`:
  `python -m cProfile -s cumulative app.py` — function-level time distribution. AI apps me
  yeh batata hai: latency LLM call me hai ya retrieval me? (Spoiler: usually LLM.)

### Clean code + tooling

- **Functions chhote** (ek kaam), **names descriptive**, comments **kyun** batayein (kya
  nahi), docstrings public API par.
- **ruff** — linter + formatter (isort/flake8/black ki jagah, fast):

```bash
pip install ruff
ruff check .        # lint
ruff format .       # format
```

- **mypy/pyright** — static type checking: `mypy src/`. CI me teeno: lint + types + tests.

## 6. Internal working

- venv = interpreter symlink + `pyvenv.cfg` + isolated `site-packages`; activate script
  sirf PATH aur VIRTUAL_ENV env var set karta hai (shell ka concept, Python ka nahi).
- pytest test discovery: `test_*.py` files, `test_*` functions; `conftest.py` fixtures
  directory-level share karta hai.
- logging hierarchy: logger names dot-separated; child loggers parent config inherit karte
  hain — `mypkg.llm` automatically `mypkg` config follow karta hai.

## 7. Visual explanation

```mermaid
flowchart LR
    code["src/mypkg"] -->|"import"| tests["tests/"]
    tests -->|"pytest fixtures"| fake["Mocks/Fakes<br/>LLM, DB"]
    tests --> report["Report + Coverage"]
    code --> lint["ruff (lint+format)"]
    code --> types["mypy (static types)"]
    lint & types & report --> ci["CI green ✅"]
```

**Diagram kya batata hai:** engineering feedback loop — code par 3 independent checks
(style, types, tests) chalte hain, sab CI me. Yeh "green CI" culture ka core hai.

## 8. Code demonstration — ek full mini-project

```text
textkit/
├── pyproject.toml
├── src/
│   └── textkit/
│       ├── __init__.py
│       └── chunking.py
└── tests/
    └── test_chunking.py
```

`pyproject.toml`:

```toml
[project]
name = "textkit"
version = "0.1.0"
requires-python = ">=3.10"

[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`src/textkit/chunking.py`:

```python
def chunk_text(text: str, size: int = 200, overlap: int = 50) -> list[str]:
    """Fixed-size chunks with overlap — RAG ingestion ka basic building block."""
    if size <= 0:
        raise ValueError("size positive hona chahiye")
    if overlap >= size:
        raise ValueError("overlap size se chhota hona chahiye")
    chunks: list[str] = []
    start = 0
    text = text.strip()
    while start < len(text):
        end = min(start + size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return chunks
```

`tests/test_chunking.py`:

```python
import pytest
from textkit.chunking import chunk_text

def test_basic_chunking():
    chunks = chunk_text("abcdefghij", size=4, overlap=0)
    assert chunks == ["abcd", "efgh", "ij"]

def test_overlap_present():
    chunks = chunk_text("a" * 10, size=4, overlap=2)
    assert len(chunks) == 4
    assert chunks[0][2:] == chunks[1][:2]      # overlap matches

def test_invalid_size():
    with pytest.raises(ValueError):
        chunk_text("abc", size=0)

def test_short_text_single_chunk():
    assert chunk_text("hi", size=10) == ["hi"]
```

## 9. Line-by-line explanation

- `overlap >= size` validation — garbage-in guard; tests isko assert karte hain.
- `start = end - overlap` — sliding window logic; `if end == len(text): break` last chunk ke
  baad infinite-loop prevention.
- `pytest.raises(ValueError)` — exception path ka test; happy path only testing = half testing.
- Test #3 overlap assertion — property-based thinking: "chunks overlap correct hai" ek
  invariant hai jo test hota hai.

## 10. Execution

=== "Windows PowerShell"

    ```powershell
    cd textkit
    py -3 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[test]"     # editable install
    pytest -v
    ```

=== "Linux / Bash"

    ```bash
    cd textkit
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[test]"
    pytest -v
    ```

## 11. Expected output

```text
tests/test_chunking.py::test_basic_chunking PASSED
tests/test_chunking.py::test_overlap_present PASSED
tests/test_chunking.py::test_invalid_size PASSED
tests/test_chunking.py::test_short_text_single_chunk PASSED
4 passed in 0.02s
```

(Project 01 me iska complete real implementation hai, tests actually run karke results
record kiye hain.)

## 12. Practical application

- Har Part 18 project isi structure par bana hai — tumhe bas pattern repeat karna hai.
- CI (GitHub Actions) me `ruff check`, `mypy`, `pytest` — teeno steps.
- Release: version bump + changelog + git tag — repeatable process.

## 13. Common mistakes

- **Global venv use karna** — dependency hell; per-project venv mandatory.
- **Tests likhna lekin CI me na chalana** — tests rotte hain; CI me mandatory.
- **print() se debug karna production me** — logging use karo (levels, structured, disable-able).
- **`pip freeze` me sab kuch dump karna** — transitive deps bhi pin ho jaate hain; apps ke
  liye theek, libraries ke liye sirf direct deps pin karo.
- **Test naam meaningless** — `test_1` nahi; `test_chunk_overlap_crosses_boundary`.

## 14. Performance aur security

- **Performance:** test suite fast rakho (mock external I/O); `-x` flag first failure par
  stop; `pytest -k pattern` selective run.
- **Security:** dependencies pin karna supply-chain defense hai; `pip-audit` regular chalao;
  CI secrets env vars se, logs me redaction.

## 15. Exercises

1. `textkit` ko upar ke structure ke saath banao aur saare tests pass karao.
2. `coverage run -m pytest && coverage report` — coverage % dekho; ek untested branch ko
   cover karo.
3. `ruff check .` ko clean karo — sab lint errors fix.
4. Logging exercise: chunking.py me logger add karo (DEBUG level per-chunk) aur output
   verify karo.

**Answers:** 1–4 hands-on; verification: `pytest -v` green, coverage report me branch
covered, ruff exit code 0.

## 16. Interview Questions

**Q1. Virtual environment kya solve karta hai?**
*Answer:* Per-project dependency isolation — version conflicts se bachav, reproducible
builds, clean uninstall. Python interpreter + site-packages ka isolated copy. Production containers me system Python pollute karne ke bajay explicit pinned `requirements.txt` / lockfile ke saath venv ya single isolated stage use hota hai.

**Q2. Mock kya hai aur kab use karte ho?**
*Answer:* External dependency ka fake implementation — LLM API, DB, time. Unit tests ko
fast/deterministic banata hai; CI me real credentials ke bina tests chalte hain. Integration
level pe phir bhi real behavior test karna hota hai (staging environments).

**Q3. Test ko maintainable kaise rakhte ho?**
*Answer:* Ek test = ek behavior; descriptive names; fixtures for setup; parametrize for
variations; mocking only at boundaries; brittle assertions avoid (exact string match nahi,
key properties).

**Q4. pyproject.toml ka role?**
*Answer:* Standardized project metadata + build config + tool config (pytest/ruff/mypy) —
ek file, sab tools. setup.py/setup.cfg ko replace karta hai (modern packaging). `src/` package layout + `pythonpath = ['src']` rakhne se tests aur packaged wheels dono identical import behavior verify karte hain.

## 17. Quick Revision

- venv per project; dependencies pinned in requirements.txt/pyproject.
- src/ layout + tests/ folder + conftest.py fixtures.
- pytest: fixtures, parametrize, monkeypatch for mocking.
- logging (levels + exception()), ruff, mypy = professional hygiene.
- CI me teeno: lint, types, tests.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Python Engineering">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Project-specific dependencies globally system Python ke bajaye `.venv` me install karna kyun zaroori hai?",
        "options": ["Har project ke pinned package versions isolate rakhne aur conflict rokne ke liye", "Python code binary compile karne ke liye", "Internet speed badhane ke liye"],
        "answer": 0,
        "explain": "Virtual environments prevent version clashes between projects."
      }
    ]
  }
  </script>
</div>

- [Async & Concurrency](async-concurrency.md) — is part ka last chapter
- [Docker & CI/CD](../devops/docker-cicd.md) — yahi checks containers me
- [Project 01](../projects/index.md) — complete implementation in practice

## 19. References

- venv — [docs.python.org/3/library/venv.html](https://docs.python.org/3/library/venv.html) (verified 2026-12-18)
- pytest — [docs.pytest.org](https://docs.pytest.org/en/stable/) (verified 2026-12-18)
- logging — [docs.python.org/3/library/logging.html](https://docs.python.org/3/library/logging.html) (verified 2026-12-18)
- pyproject (PEP 621) — [packaging.python.org](https://packaging.python.org/en/latest/specifications/pyproject-toml/) (verified 2026-12-18)
