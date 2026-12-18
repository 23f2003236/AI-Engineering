---
title: Git & GitHub
---

# Git & GitHub — Version Control aur Collaboration

## 1. Introduction

Git tumhara **time machine** hai aur GitHub tumhara **collaboration platform**. AI Engineering
me Git ka ek extra-critical role hai: **secrets protection**. Ek `nvapi-...` key agar git
history me chali gayi, to use hataana mushkil hai — purane commits me wo hamesha rahegi. Is
chapter me Git ka practical working knowledge banate hain, jaise professional teams use karti hain.

## 2. Why does this exist?

Imagine karo: tumne RAG app ke 3 din ka code likha, phir ek "chhota refactor" ne sab kuch tod
diya. Bina Git ke: gone forever. Git ke saath: `git checkout <commit>` — 30 seconds me wapas.
Aur GitHub Actions ke through tumhari book/site/projects **automatically build aur deploy**
hote hain — [Docker & CI/CD chapter](../devops/docker-cicd.md) ka pura mechanism isi par
based hai.

## 3. Learning objectives

- Repo, commit, branch, merge, rebase ka working model
- Merge conflicts ko handle karna bina darr ke
- Pull request workflow aur code review basics
- GitHub Actions fundamentals (CI/CD)
- `.gitignore` se secrets aur build artifacts bachana

## 4. Prerequisites

[Terminal Basics](terminal-basics.md) — command line comfortable ho.

## 5. Conceptual explanation

### Git ka mental model: snapshots + graph

Git history ek **DAG** (directed acyclic graph) hai — har commit ek snapshot hai jo parent(s)
ki taraf point karta hai. Branch = sirf ek moving pointer naam ke saath. Yeh mental model
rakho to merge/rebase ka darr khatam ho jayega:

- **Commit** = snapshot + message + author + timestamp.
- **Branch** = lightweight pointer (`main`, `feature/rag-ingestion`).
- **HEAD** = tumhari current position.
- **Remote** = GitHub par hosted copy (`origin`).

```mermaid
gitGraph
    commit id: "init"
    commit id: "scaffold"
    branch feature/rag-chunking
    commit id: "chunker v1"
    commit id: "tests"
    checkout main
    merge feature/rag-chunking id: "PR #12 merged"
    commit id: "v0.1 release"
```

**Diagram kya batata hai:** feature branch main se nikla, do commits huye, phir PR merge se
main me aa gaya. History linear-ish rehti hai aur har feature ka context alag hai.

### Core workflow

```bash
git status                          # kya chal raha hai
git add src/chunking.py             # stage karo (ya git add -p for review)
git commit -m "feat: recursive chunker with overlap"
git switch -c feature/rag-chunking  # naya branch banao + switch
git push -u origin feature/rag-chunking
```

Commit message convention (Conventional Commits widely accepted): `feat:`, `fix:`, `docs:`,
`refactor:`, `test:`, `chore:` — changelog automation aur review me help karta hai.

### Merge vs Rebase

- **Merge** (`git merge feature/x`): dono histories ko milata hai, merge commit banata hai.
  History "real" rehti hai.
- **Rebase** (`git rebase main`): tumhare feature commits ko utaar ke main ke latest point ke
  **upar replay** karta hai. History linear hoti hai, lekin **pushed/public branches ko rebase
  na karo** — team ke liye history rewrite hota hai.

Rule of thumb: apne local feature branch ko rebase karo, main me merge **PR ke through** karo.

### Merge conflicts — bina darr ke

Conflict ka matlab: do branches ne same lines change ki. Git markers daal deta hai:

```text
<<<<<<< HEAD
chunk_size = 512
=======
chunk_size = 1024
>>>>>>> feature/rag-chunking
```

Steps: file kholo → dono versions dekho → correct final version likho → markers delete karo →
`git add` → `git rebase --continue` / `git commit`. Test zaroor chalao after resolution.

### Remote repositories aur pull requests

PR (pull request) = "mere branch ko main me merge karo" + review + CI checks. Professional
flow: **feature branch → PR → review → CI green → squash/rebase merge → delete branch.**

### GitHub Actions fundamentals

`.github/workflows/*.yml` me workflows define hote hain: events (`push`, `pull_request`),
jobs, steps. Is repo me `deploy.yml` hai jo `mkdocs build --strict` chala ke GitHub Pages par
publish karta hai. CI me tum pytest/lint bhi chala sakte ho —
[Part 15](../devops/docker-cicd.md) me full CI/CD banayenge.

### .gitignore — security ka pehla kadam

```gitignore
# Secrets — NEVER commit
.env
*.key

# Build artifacts
site/
__pycache__/
.venv/
```

**Golden rule:** `.env` file template (`.env.example`) commit karo jisme keys ke naam ho lekin
values nahi. Actual `.env` sirf local machine par.

## 6. Internal working

Git internally 3 areas manage karta hai: **working directory** (tumhari files), **staging
area/index** (next commit ka draft), **repository** (committed history). `git add` = working →
staging; `git commit` = staging → repo. Yeh 3-area model samajh lo, to `git diff` variants
(`git diff`, `git diff --staged`) meaningful ho jayenge.

Commit internally ek object hai: tree (file structure snapshot) + parent(s) + metadata.
Branches sirf 41-byte pointer files hain — isliye branching itni sasti hai.

## 7. Visual explanation

Upar `gitGraph` diagram branch/merge ka flow dikha deta hai. Recovery paths ka quick map:

| Situation | Command |
|---|---|
| Uncommitted changes discard | `git restore <file>` |
| Last commit message fix (not pushed) | `git commit --amend` |
| Commit undo, changes rakhna | `git reset --soft HEAD~1` |
| Pushed branch par galat commit | revert karo (`git revert <sha>`) — rewrite mat karo |
| Kisi purane state pe dekhna | `git checkout <sha>` (detached HEAD — experiment only) |

## 8. Code demonstration — pehla repo end-to-end

```bash
# 1. Repo initialise
mkdir atlas-demo && cd atlas-demo
git init

# 2. Pehli files
echo "# Atlas Demo" > README.md
printf ".env\nsite/\n__pycache__/\n" > .gitignore

# 3. Commit
git add README.md .gitignore
git commit -m "chore: initial commit with gitignore"

# 4. Branch + kaam
git switch -c feature/hello
echo "print('hello atlas')" > hello.py
git add hello.py
git commit -m "feat: hello script"

# 5. History dekho
git log --oneline --graph --all
```

## 9. Line-by-line explanation

- `git init` — current folder me `.git/` repository banata hai.
- `printf ... > .gitignore` — ignore rules pehle, files baad me (security-first habit).
- `git add` — staging area me daalta hai; commit ke pehle `git status` se verify karo ki
  koi secret stage to nahi hui.
- `git switch -c` — naya branch (purana `git checkout -b` bhi hai; `switch` modern hai).
- `git log --oneline --graph --all` — compact visual history.

## 10. Execution aur 11. Expected output

```text
* f3a2c1 (feature/hello) feat: hello script
* 9d8c7b (main) chore: initial commit with gitignore
```

(Hashes tumhare machine pe alag honge — yeh normal hai.)

## 12. Practical application

- **Is book repo ka deploy flow:** push to `main` → Actions workflow → strict build →
  Pages publish. ([deploy.yml](https://github.com/23f2003236/AI-Engineering/blob/main/.github/workflows/deploy.yml))
- **Project repos** (Part 18) me tum feature branches + PRs use karoge — portfolio me yehi
  dikhta hai ki tum professional workflow jaante ho.
- **Code review culture:** PR descriptions me "kya/kya nahi included hai" likhna ek aadat
  banao.

## 13. Common mistakes

- **`.env` commit ho gaya** — turant key **rotate** karo (provider dashboard se), history se
  remove karna (`git filter-repo`) backup strategy hai, lekin key rotation mandatory hai.
- **`git push --force` shared branch par** — team ki history udd jaati hai; `--force-with-lease`
  se bhi sirf apne feature branches par.
- **Commit messages "update", "fix stuff"** — 6 mahine baad tum khud confuse hoge. Meaningful
  messages likho.
- **Sab kuch ek commit me** — atomic commits (ek logical change per commit) review aur revert
  dono easy karte hain.

## 14. Performance aur security

- **Performance:** bade repos me shallow clone (`--depth 1`) CI me fast hota hai; `.gitignore`
  se build artifacts track na ho.
- **Security:** GitHub pe secret scanning on karo; Personal Access Tokens ko expiry ke saath
  do; Actions me secrets ko `secrets.*` se inject karo (logs me redacted hote hain).

## 15. Exercises

1. `atlas-demo` repo me ek conflict intentionally create karo: do branches se same file
   ke alag changes, phir merge karke resolve karo.
2. `git log --graph --all` ka output 5 min padho — jab tak har line ka matlab clear na ho.
3. `.env.example` pattern implement karo: ek dummy `.env` banao, verify karo `git status`
   me ignored dikhe.

**Answers:** 1 — merge conflict markers `<<<<<<<` aayenge; resolution ke baad commit ho
jayega. 2 — `*` lines commits hain, diverging branches dikhengi. 3 — `.gitignore` me `.env`
ho to `git status` clean dikhayega (ya `.env` ko explicitly untracked-as-ignored dikhaayega).

## 16. Interview Questions

**Q1. Merge aur rebase me difference, aur kab kaun use karna chahiye?**
*Answer:* Merge histories ko preserve karta hai (merge commit), rebase commits ko naye base
par replay karta hai (linear history). Local/unpushed work → rebase theek; shared/pushed
branches → rebase avoid; production main → PR merge.

**Q2. Git me staging area kya hai aur kyun hai?**
*Answer:* Index — next commit ka draft. Isse tum selectively files/lines commit kar sakte ho
(`git add -p`), aur commit ke pehle exact content review kar sakte ho.

**Q3. Agar API key accidentally push ho jaaye, kya karoge?**
*Answer:* (1) key rotate immediately, (2) repo/access audit, (3) `git filter-repo`/BFG se
history rewrite + force-push (agar policy allow kare), (4) prevention: pre-commit secret
scanning hooks. Rotation is non-negotiable.

**Q4. GitHub Actions me secrets kaise use karte hain?**
*Answer:* Repo settings → Actions secrets; workflow me `${{ secrets.NAME }}` env var ya step
input ke roop me; logs me auto-masked hote hain. Static site deployment ke liye koi secret
chahiye nahi (public repo + Pages).

## 17. Quick Revision

- Commit = snapshot; branch = pointer; staging = draft area.
- Feature branch + PR + CI = professional flow.
- Rebase local work ke liye, merge shared integration ke liye.
- `.env` kabhi commit nahi; key leak ho to rotate first.

## 18. Related Chapters

<div class="atlas-quiz" data-title="Quick Knowledge Check — Git & GitHub">
  <div class="atlas-quiz-body"></div>
  <script type="application/json">
  {
    "questions": [
      {
        "q": "Shared `main` branch par already-pushed public commits ko `git push --force` karna dangerous kyun hota hai?",
        "options": ["Teammates ki local git history rewrite/conflict ho jaati hai", "GitHub `.gitignore` delete kar deta hai", "Python syntax change hota hai"],
        "answer": 0,
        "explain": "Rewriting shared public history breaks collaborators' clones; use `git revert` on shared branches."
      }
    ]
  }
  </script>
</div>

- [Docker & CI/CD](../devops/docker-cicd.md) — Actions ka full engineering use
- [Part 18 Projects](../projects/index.md) — real repos me yeh workflow apply karna

## 19. References

- Git documentation — [git-scm.com/docs](https://git-scm.com/docs) (verified 2026-12-18)
- GitHub Actions docs — [docs.github.com/actions](https://docs.github.com/en/actions) (verified 2026-12-18)
- Conventional Commits — [conventionalcommits.org](https://www.conventionalcommits.org/) (verified 2026-12-18)
