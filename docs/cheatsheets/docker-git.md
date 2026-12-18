---
title: Docker & Git Cheatsheet
tags: [cheatsheet, devops, git]
---
# 🐳 Docker & Git Cheatsheet

<button type="button" class="atlas-complete atlas-print-btn" onclick="window.print()">🖨️ Print / Save as PDF</button>

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
RUN useradd -m appuser && chown -R appuser /app
USER appuser
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
# Daily Git workflow
git checkout -b feat/hybrid-rerank
git status && git diff
git add -p && git commit -m "feat: add lexical reranker"
git fetch origin && git rebase origin/main
git reset --soft HEAD~1   # undo last commit keeping staged changes
```

- **Rule:** Never `COPY .env` into Docker images; inject secrets at runtime (`env_file` / cloud secret manager).
