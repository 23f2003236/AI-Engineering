# Contributing to AI Engineering Atlas

Contributions welcome hain — chapters improve karna, code verify karna, naye examples
likhna, typos fix karna — sab valuable hai. Yeh guide discipline define karti hai taaki
book ki **anti-hallucination standards** maintain rahen.

## Content standards (non-negotiable)

1. **Hinglish teaching style** — natural Indian Hinglish, technical terms English me.
   Textbook-Hindi translation se bacho.
2. **Chapter template follow karo** — problem → why → concept → internals → diagram →
   code → execution (dono OS tabs) → output → mistakes → exercises+answers → interview
   Q&A → revision → references. Small topics me unnecessary sections force mat karo.
3. **Windows PowerShell + Linux Bash dono** — har command ke dono variants (tabbed
   format). Linux-only commands bina PowerShell alternative ke accept nahi hongi.
4. **Verify before you claim:**
   - Naya code example → actually run karke output record karo.
   - Version-sensitive claims → official docs se verify + SOURCE_REGISTER.md me entry
     (topic, source, version, date, notes).
   - Naya diagram → browser me render check (Mermaid) + "diagram ke baad explanation"
     rule.
5. **NVIDIA model IDs kabhi hardcode nahi** — `NVIDIA_MODEL` env var + catalog
   verification note. Free quota assumptions explicitly label karo.
6. **Secrets kabhi nahi** — `.env` patterns only; `.env` git-ignored hai; keys logs/
   screenshots/docs me nahi.

## Workflow

```bash
# 1. Fork + clone + branch
git switch -c feat/<topic-or-fix>

# 2. Setup
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 3. Content edits (docs/) + project code (projects/)

# 4. Quality gates — teeno green hona chahiye
mkdocs build --strict          # link/nav warnings fail
pytest -v                      # projects ke andar
ruff check .                   # project code (optional but recommended)

# 5. PR with description: kya/kya-nahi included, verification evidence
```

## Commit convention

Conventional Commits: `docs:`, `feat:`, `fix:`, `test:`, `chore:` — e.g.,
`docs(rag): add parent-child chunking exercise answers`.

## Reporting issues

- **Broken link/diagram:** page + section mention karo.
- **Wrong technical claim:** source citation ke saath (official docs preferred).
- **Version drift:** SOURCE_REGISTER.md ki entry point karke batao kya badla.
- **OS-specific command issue:** kaunsa OS + exact error.

## Content review checklist (reviewers ke liye)

- [ ] Hinglish natural hai? (translated-Hindi nahi)
- [ ] Dono OS tabs hain?
- [ ] Code runnable + output honest (actually run kiya)?
- [ ] Diagram render hota hai + explanation hai?
- [ ] Exercises ke answers complete?
- [ ] Interview answers technically correct?
- [ ] Sources real + verified + SOURCE_REGISTER me logged?
- [ ] Koi placeholder (【…】, TODO, XXX) nahi bacha?

## Toolchain Pins & Ecosystem Migration Plan

`requirements.txt` me website build dependencies exact-pinned hain:
- `mkdocs==1.6.1`, `mkdocs-material==9.8.3`, `pymdown-extensions==14.0`, plus `rss`, `git-revision-date-localized`, `redirects`, `minify`, aur `glightbox` plugins.

**Kyun exact-pinned?**
- Material for MkDocs upstream ne announce kiya hai ki security/critical maintenance **May 5, 2027** tak rahegi jabki naya successor toolchain (**Zensical** / **ProperDocs**) evolve ho raha hai.
- **Migration policy:** Jab tak hamare sabhi plugins (`rss`, `git-revision-date-localized`, `tags`, `redirects`, `minify`, `glightbox`) aur `overrides/main.html` templates 100% cleanly successor build par verify nahi hote, production `main` pinned `mkdocs==1.6.1` par hi rehta hai. Scratch branch check (`test/properdocs-check` with `properdocs 1.6.7 --strict`) ne `exit=0` (`31.62s`) confirm kiya (future warning: rename `mkdocs.yml` -> `properdocs.yml` when switching).
