---
title: Docker & CI/CD
---

# Docker & CI/CD — AI Service ko Build, Ship aur Operate karna

## 1. Introduction

"Meri machine pe chalta hai" ka industry-grade solution: **containers**. Yeh chapter
FastAPI AI service ka production Dockerfile, Compose stack (app + Postgres + Redis), aur
GitHub Actions CI/CD pipeline banata hai — is book khud isi pattern se deploy hoti hai
(workflow: [.github/workflows/deploy.yml](https://github.com/23f2003236/AI-Engineering/blob/main/.github/workflows/deploy.yml)).

## 2. Why does this exist?

Deployment drift bugs (dev/prod alag versions), dependency chaos, "works locally" syndrome
— containers = environment ka immutable package. CI/CD = har change automated quality
gates + repeatable deploys. AI apps me extra: secrets (provider keys), background workers,
aur stateful dependencies (DB/vector store) — Compose/infra planning isi me aata hai.

## 3. Learning objectives

- Dockerfile: multi-stage builds, layer caching, non-root, healthcheck
- Compose: multi-service local stack + networking + volumes
- Env vars & secrets management (container context)
- GitHub Actions: CI (lint/type/test) + deploy workflows
- Production paths: VM+compose, managed containers, serverless — tradeoffs
- Health checks, backups, monitoring basics

## 4. Prerequisites

[Python Engineering](../python/python-engineering.md) + [Git & GitHub](../computer-science/git-github.md).

## 5. Conceptual explanation

### Dockerfile — AI service ka production shape

```dockerfile
# multi-stage: build tools final image se bahar
FROM python:3.12-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
# security: non-root user
RUN useradd -m appuser
WORKDIR /app
COPY --from=builder /install /usr/local
COPY . .
USER appuser
# healthcheck: orchestrator/container ko liveness signal
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

Layer caching ka physics: `requirements.txt` pehle copy (rarely changes → pip install
cached), phir code copy (har commit) — build seconds me. `--no-cache-dir` + slim base =
small image. Non-root = container escape surface kam.

### Docker Compose — local full stack

```yaml
services:
  api:
    build: .
    ports: ["8000:8000"]
    env_file: .env                 # git-ignored; secrets compose me env_file/env se
    depends_on:
      postgres: { condition: service_healthy }
      redis: { condition: service_started }
    environment:
      DATABASE_URL: postgresql+asyncpg://atlas:atlas@postgres:5432/atlas
      REDIS_URL: redis://redis:6379/0
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_USER: atlas
      POSTGRES_PASSWORD: atlas     # local-only; prod me secret manager
      POSTGRES_DB: atlas
    volumes: [pgdata:/var/lib/postgresql/data]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U atlas"]
      interval: 5s
      retries: 5
  redis:
    image: redis:7-alpine
volumes:
  pgdata:
```

- **Service names = DNS** (container networking: `postgres` hostname) —
  [networking chapter](../computer-science/networking-web.md) ka practical form.
- **Volumes** = persistent data (DB data container restart me survive).
- `env_file` — secrets container me inject; **image me bake nahi hote**.

### GitHub Actions — CI pipeline

```yaml
name: ci
on: [push, pull_request]
jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - run: ruff check .
      - run: mypy src/
      - run: pytest -q              # mocked tests — koi real API key nahi
```

Deploy job CI pass ke baad: Docker image build/push (registry) ya direct host deploy —
[repo ka Pages deploy workflow](https://github.com/23f2003236/AI-Engineering/blob/main/.github/workflows/deploy.yml) static site ka simplest example hai
(build → artifact → publish). **CI me mocked tests** — real API calls nahi
([testing discipline](../python/python-engineering.md)).

### Production paths — economic decision table

| Path | Kab | Cost | Ops burden |
|---|---|---|---|
| VM + Docker Compose (Hetzner/DO/etc.) | Solo/small, full control | $5–20/mo | You own patching/backups |
| Managed containers (Fly/Render/Railway-type) | Fast shipping, no servers | Usage-based | Low |
| Kubernetes | Team + scale + many services | High (cluster + skills) | High |
| Serverless (per-endpoint) | Spiky traffic | Pay-per-use | Cold starts (LLM apps me careful) |

**Economical default for AI API:** small VM + Compose + Caddy (auto-HTTPS reverse proxy)
+ backups script. **Free-tier reality check:** tiers change ho sakte hain — current terms
verify karke use karo; kabhi assume mat karo ki free permanently hai.

### Health checks, backups, monitoring

- `/health` endpoint (DB ping include at "ready" level; liveness vs readiness alag
  concepts).
- Backups: DB dump cron (`pg_dump`) + off-site copy; restore **drill** karo (backup jo
  restore nahi hua = backup nahi).
- Monitoring: uptime checker + [metrics/alerts](../production-ai/reliability-observability.md).

## 6. Internal working

Docker = kernel namespaces + cgroups (isolation) + layered filesystem (images = read-only
layers + container writable layer). Compose = docker engine ka declarative orchestration.
Actions runner = ephemeral VM per job — steps shell commands (isi liye
[terminal basics](../computer-science/terminal-basics.md) matter).

## 7. Visual explanation

```mermaid
flowchart LR
    Push["git push"] --> CI["CI: lint → types → tests"]
    CI -->|"pass"| IMG["Docker build + push registry"]
    IMG --> CD["Deploy: compose pull + up"]
    CD --> HC["Health check → traffic switch"]
    CI -->|"fail"| BLOCK["Deploy blocked ❌"]
```

## 8. Code demonstration — full local stack test

```bash
# 1. Build + up
docker compose up -d --build

# 2. Health verify
curl -s http://localhost:8000/health        # {"status":"ok"}

# 3. Logs dekho
docker compose logs -f api --tail 20

# 4. DB connectivity from inside network
docker compose exec api python -c "print('DB URL injected:', __import__('os').environ['DATABASE_URL'])"

# 5. Down + data survives
docker compose down && docker compose up -d && docker compose exec postgres pg_isready
```

Expected: health `ok`, logs me startup lines, `DATABASE_URL` me **`postgres` hostname**
(Compose DNS), `pg_isready` → `accepting connections`.

## 9. Common mistakes

- **`.env` image me COPY** — secrets image layers me permanent; runtime env only.
- **`latest` base image tag** — nondeterministic builds; pinned tags.
- **Root user chalana** — unnecessary privilege; non-root.
- **Healthcheck skip** — orchestrator ko liveness pata nahi; crash loops invisible.
- **CI me real API keys** — secrets leakage + billing; mocked tests only.
- **Compose me passwords plain + committed** — local demo theek, prod = secret manager.

## 10. Practical application, exercises, interview (condensed)

**Exercises:**
1. Project 02 ka Dockerfile+compose likho aur full stack chalao.
2. CI workflow add karo (lint/types/tests) — green badge verify.
3. Backup script: `pg_dump` cron + restore test.
4. Caddy reverse proxy + HTTPS local domain test karo.

**Interview Q: Multi-stage build kyu?** — Build deps (compilers) final image se hata
kar size + attack surface kam; requirements layer caching se fast rebuilds.

**Interview Q: Deploy strategy?** — Rolling (compose pull/up) small scale; blue-green
ya canary jab traffic/risk justify kare; migrations additive-first
([DBMS chapter](../databases/dbms-fundamentals.md)).

**Interview Q: Secrets production me?** — Secret manager / platform secrets → runtime
env injection; rotation policy; image/logs me kabhi nahi.

## 11. Quick Revision

- Multi-stage + pinned + non-root + healthcheck = production Dockerfile shape.
- Compose: service DNS, volumes, env_file; full local stack in one command.
- CI gates: lint → types → mocked tests → build → deploy.
- Economic path: small VM + compose + Caddy; managed containers for speed; K8s only
  when justified.

## 12. Related Chapters & References

<div class="atlas-quiz" data-title="Quick Knowledge Check — Docker & CI/CD">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Dockerfile me `COPY requirements.txt .` aur `RUN pip install` ko `COPY . .` se PEHLE kyun rakhte hain?",
        "options": ["Layer caching ke liye — code change par slow pip install dobara na chale", "Security key hide karne ke liye", "Port 8000 open karne ke liye"],
        "answer": 0,
        "explain": "Docker layer cache tabhi hit hota hai jab pichhli layers unchanged hon; dependencies code se kam badalti hain."
      },
      {
        "q": "CI pipeline me LLM tests kaise chalane chahiye?",
        "options": ["Mocked transports se fast aur deterministic (no live API key dependency)", "Har commit par paid frontier APIs call karke", "Tests skip karke"],
        "answer": 0,
        "explain": "Mocked CI tests fast, free, aur deterministic hote hain; live smoke checks alag gated schedule par chalte hain."
      }
    ]
  }
  </script>
</div>

- [Reliability](../production-ai/reliability-observability.md) · [Projects](../projects/index.md)

**References** (verified 2026-12-18):
- Docker docs — [docs.docker.com](https://docs.docker.com/)
- Compose file reference — [docs.docker.com/compose](https://docs.docker.com/compose/)
- GitHub Actions — [docs.github.com/actions](https://docs.github.com/en/actions)
- Caddy (auto-HTTPS) — [caddyserver.com](https://caddyserver.com/)

## Flashcard Interview Q&As (Deep Review)

**Q1. Docker multi-stage builds Python AI images ka size aur attack surface kaise reduce karte hain?**
*Answer:* Builder stage `gcc`/build-essential se wheels compile karta hai aur runtime slim stage sirf compiled `.venv` aur `src/` copy karta hai — compilers aur build secrets final image me nahi jaate aur image size 3x–5x ghat jaata hai. `[tags: devops, docker]`

**Q2. Dockerfile me `COPY . .` se pehle `COPY requirements.txt .` aur `pip install` rakhne se CI build fast kaise hoti hai?**
*Answer:* Docker layer caching unchanged layers reuse karta hai; dependencies file alag pehle copy karne se har minor `.py` code edit par poora `pip install` rebuild nahi hota jab tak dependencies na badlein. `[tags: devops, docker]`

**Q3. Container ko `root` user ke bajay dedicated non-root user (`USER appuser`) par chalana kyun zaroori hai?**
*Answer:* Agar FastAPI/MCP runtime me koi RCE ya path escape vulnerability exploit ho jaaye toh non-root container host filesystem aur privileged kernel capabilities tak escalation blast radius limit karta hai. `[tags: devops, security]`

**Q4. `.dockerignore` missing hone par production builds me kya silent security aur speed disaster hota hai?**
*Answer:* `.git/`, `.env`, local SQLite `.db` dumps, aur `.venv/` image context me copy hokar secrets image layers me bake ho sakte hain aur build context upload gigabytes tak slow ho jaata hai. `[tags: devops, docker]`

**Q5. Python container logs me `PYTHONUNBUFFERED=1` aur `PYTHONDONTWRITEBYTECODE=1` kyun set karte hain?**
*Answer:* Buffered stdout container crash hone par final traceback logs flush kiye bina kho sakta hai (`PYTHONUNBUFFERED=1` instant log stream deta hai), aur `.pyc` bytecode skips read-only container layers me clean rehte hain. `[tags: devops, python]`

**Q6. GitHub Actions CI pipeline me path filters aur pip cache ke bawajood security gates kya hone chahiye?**
*Answer:* Pinned dependency audit, ruff lint, coverage-gated unit tests (`--cov-fail-under=80`), secret-scanning (gitleaks), aur strict docs/data freshness diff gates PR merge hone se pehle bugs block karte hain. `[tags: devops, ci]`

**Q7. Container healthcheck (`HEALTHCHECK` / K8s liveness vs readiness probes) streaming pods par kaise tune karte hain?**
*Answer:* Liveness sirf light process check (`/healthz`) rakho taaki slow LLM upstream container kill-loop na start kare, jabki readiness (`/readyz`) DB/index ready na hone tak load-balancer routing hold rakhe. `[tags: devops, kubernetes]`

**Q8. Image digests (`@sha256:...`) ya explicit version tags vs `:latest` deploy rollbacks ko deterministic kaise banate hain?**
*Answer:* `:latest` mutable tag hai — different nodes alag image versions pull kar sakte hain aur rollback broken rehta hai; immutable Git-SHA tags + image digests bit-exact reproducible deploys dete hain. `[tags: devops, deployment]`

**Q9. Docker Compose me SQLite/vector persistence ke liye named volumes vs bind mounts ka kya tradeoff hai?**
*Answer:* Bind mounts local dev live-reload ke liye convenient hain par host file permission mismatches laa sakte hain; named volumes Docker-managed persistence aur cleaner backup lifecycle dete hain (single-node scale par). `[tags: devops, docker]`

**Q10. Zero-downtime rolling deploy ke dauran graceful shutdown (`SIGTERM` + `stop_grace_period`) kyun critical hai?**
*Answer:* Rolling update old pod band karte waqt in-flight SSE token streams aur DB writes 10–30s le sakte hain; readiness flip + adequate grace period abrupt client stream disconnects rokta hai. `[tags: devops, kubernetes]`

**Q11. GitHub Actions `permissions:` least-privilege principle CI supply-chain security kaise improve karta hai?**
*Answer:* Default broad write tokens avoid karke workflow level par `contents: read` (aur sirf deploy job me `pages: write`) declare karne se compromised third-party Action PR me code push nahi kar sakta. `[tags: devops, security]`

**Q12. Docker container me `uvicorn --workers 4` vs Kubernetes 4 single-worker replicas me memory aur failure isolation kaise alag hai?**
*Answer:* Multi-worker single container ek OOM par saare 4 workers aur shared host container crash kara sakta hai aur per-process memory caches duplicate karta hai; K8s single-worker pods granular autoscaling aur clean memory cgroups dete hain. `[tags: devops, scaling]`
