# PROMPTS — StudyBot MLOps

Three prompts for Claude Code. Used by the maintainer.

> **Note for contributors:** `PROGRESS.md` and `CLAUDE.md` are **maintainer-private**
> files that live only on the maintainer's laptop and are gitignored. If you see
> Claude Code references to them, they live in your local clone but are never
> pushed. This is by design.

- **KICKOFF** — paste once at the very first session.
- **CHECKPOINT** — paste before you stop working, every session.
- **RESUME** — paste when you come back, every session.

---

## File visibility cheat-sheet

| File | Where it lives | Pushed to GitHub? | Edited by |
|---|---|---|---|
| `README.md` | repo | yes | maintainer (PR) |
| `CHECKLIST.md` | repo | yes | maintainer (PR) |
| `PROMPTS.md` | repo | yes | maintainer (PR) |
| `CONTRIBUTING.md` | repo | yes | maintainer (PR) |
| `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CODEOWNERS` | repo | yes | maintainer (PR) |
| `.github/*` | repo | yes | maintainer (PR) |
| `src/`, `tests/`, `scripts/` | repo | yes | anyone (PR) |
| `CLAUDE.md.template` | repo | yes | maintainer (PR) |
| **`CLAUDE.md`** | local only | **no, gitignored** | Claude Code (local) |
| **`PROGRESS.md`** | local only | **no, gitignored** | Claude Code (local) |
| **`.studybot-local/`** | local only | **no, gitignored** | maintainer scratchpad |
| `.env` | local only | no, gitignored | maintainer |
| `data/pdfs/`, `data/chroma/`, `mlruns/` | local only | no, gitignored | pipeline |

---

## 1. KICKOFF PROMPT (first session only)

```
You are the lead engineer for a school MLOps project called StudyBot, working
on the MAINTAINER's local laptop. There is one other contributor who will work
through GitHub PRs only.

READ FIRST, IN ORDER:
1. README.md — what we are building and why
2. CHECKLIST.md — phases and acceptance criteria
3. PROMPTS.md — file visibility cheat-sheet (important: some files are local-only)

OUTPUT BUDGET FOR THIS SESSION: terse. No filler, no recaps of what I just said,
no "Certainly!" preambles. Code and short bullet rationale only.

PROJECT IN ONE PARAGRAPH:
A RAG-based study assistant for Moroccan lycée students (French and Arabic only).
Users pick their level and branch, then ask questions answered strictly from
uploaded PDF textbooks. Supports two LLM backends switchable at runtime: DeepSeek
and OpenAI. Out-of-scope questions must be refused. Accuracy and groundedness
matter more than fluency. MLOps tooling (DVC, MLflow, eval harness, structured
logs, Prometheus, CI) is core. A learned scope classifier is fully scaffolded
but DORMANT — interface, training script, registry slot, config switch all exist;
no model is trained in v1. This is deliberate and documented.

PUBLIC vs PRIVATE FILES (CRITICAL — re-read PROMPTS.md if unsure):
- PRIVATE (gitignored, local only): PROGRESS.md, CLAUDE.md, .env,
  .studybot-local/, data/pdfs/, data/chroma/, mlruns/, models/*.pkl.
- PUBLIC (in repo, contributor sees them): everything else.
- When you create a maintainer-only file, add it to .gitignore IN THE SAME
  COMMIT or DON'T COMMIT IT AT ALL. Never push PROGRESS.md or CLAUDE.md.
- CLAUDE.md.template (public) is the shareable shell; CLAUDE.md (private) is
  the maintainer's actual working copy.

STACK (do not deviate without asking):
- Python 3.11, FastAPI, ChromaDB, sentence-transformers
  (paraphrase-multilingual-MiniLM-L12-v2), pypdf, langdetect, pydantic-settings.
- MLflow (local file backend), DVC (local remote), scikit-learn (dormant Phase 7).
- pytest + httpx, Docker + docker-compose.
- Pre-commit: ruff, bandit, detect-secrets.
- GitHub Actions for CI.

NO GPU. NO COLAB. Laptop + Docker only.

TASKS FOR THIS SESSION (stop after these):
1. Create CLAUDE.md.template (public, committed) AND CLAUDE.md (private, gitignored)
   at the repo root with the standing rules block I give below. CLAUDE.md is a
   copy of the template plus any maintainer-private notes.
2. Scaffold the repo per the structure in CHECKLIST.md Phase 0 (full tree
   including empty `routing/`, `eval/`, `monitoring/`, `mlops/`,
   `models/scope_classifier/` with `.gitkeep` files where needed).
3. Write Dockerfile + docker-compose.yml + .dockerignore + .gitignore + .env.example.
   .gitignore MUST include: PROGRESS.md, CLAUDE.md, .studybot-local/, .env,
   data/pdfs/, data/chroma/, mlruns/, models/scope_classifier/*.pkl,
   __pycache__/, .venv/, *.pyc, .pytest_cache/, .ruff_cache/.
4. Write requirements.txt with PINNED versions, nothing else.
5. Add .pre-commit-config.yaml (ruff, bandit, detect-secrets, EOF, trailing whitespace).
6. Write scripts/setup.sh — one-shot installer for a new contributor (venv,
   pip install -r requirements.txt, pre-commit install, docker compose build).
   Must be idempotent and fail loudly if any step fails.
7. Write SECURITY.md stub (how to report a vulnerability, scope of the project).
8. Run `docker compose build` and confirm it succeeds.
9. Run `pre-commit run --all-files` and confirm green.
10. Initialize PROGRESS.md (local only, gitignored) with one line per file
    created and the next phase.
11. Stop. Wait for me to review before Phase 0.5 (GitHub governance).

STANDING RULES — write these into CLAUDE.md.template (and CLAUDE.md) verbatim:
- Be terse. No restating the request. No "Great question!" Bullets > prose.
- Never invent libraries or APIs. If unsure, ask.
- Never commit secrets. Use .env. detect-secrets enforces.
- Never push to git. Maintainer pushes. You stage and commit when told "commit".
- Never push directly to main — even maintainer goes via PR. New work goes on a
  branch named `<type>/<short-description>` (e.g. `feat/ingestion-loader`).
- Before any commit: `ruff check . && pytest -q && bandit -r src/ -ll`.
  If any fail, do not commit — show the failure and stop.
- For every commit: conventional commit message, subject under 72 chars.
- After every commit: append to PROGRESS.md:
  `YYYY-MM-DD HH:MM | <sha-short> | <subject>`.
- PROGRESS.md and CLAUDE.md are MAINTAINER-PRIVATE. They are gitignored.
  Never stage them. If you see them in `git status` somehow, stop and tell me.
- When reading files, prefer `rg` and targeted reads over dumping whole files.
  Do not cat files over 200 lines unless asked.
- When researching, use subagents.
- Use /compact past 50 turns. Tell me first.
- /cost every 20 turns, report in one line.
- If a task needs more than 5 files changed, propose a plan first.
- No new dependencies without listing: why, size, license, last-release-date.
  Add to a separate commit so the PR is easier to review.
- Refuse-out-of-scope is a CORE feature. Test it explicitly.
- Track B (Phase 7) is DORMANT. Do not generate synthetic labels. Do not pretend
  the classifier works. The honest design is "wired and dormant".

CONFIRM you have read README.md, CHECKLIST.md, and PROMPTS.md by listing the
section headings of each, then start Phase 0. Do not ask clarifying questions
unless the docs contradict themselves.
```

---

## 2. CHECKPOINT PROMPT (paste before you stop, every time)

```
CHECKPOINT. We are stopping. Do exactly this, in order, then stop:

1. Run `git status` and `git diff --stat`. Show me both.
2. CONFIRM that PROGRESS.md and CLAUDE.md are NOT in the index. If they are,
   `git restore --staged PROGRESS.md CLAUDE.md` and tell me.
3. If anything else is uncommitted:
   a. Run ruff, pytest, bandit. If any fail, tell me and stop — do NOT commit.
   b. If all pass, stage and commit with a conventional-commit message on the
      current feature branch. Do NOT commit to main directly.
4. Run `git log --oneline -n 10` and show it.
5. Append a CHECKPOINT block to PROGRESS.md (local, gitignored) at the bottom,
   formatted exactly:

   ## CHECKPOINT YYYY-MM-DD HH:MM
   - Phase: <current phase from CHECKLIST.md>
   - Branch: <current git branch>
   - Last commit: <sha-short> <subject>
   - State: <one sentence on what works>
   - Next action: <single, concrete, unambiguous next step>
   - Open questions: <bullets, or "none">
   - Blockers: <bullets, or "none">
   - Files in flight: <paths with uncommitted edits, or "none">
   - PR status: <draft / open #N / merged / none>

6. Print the CHECKPOINT block back to me so I can verify before I close.
7. Stop. Do not start new work.

Token budget for this whole checkpoint: under 500 output tokens. Be terse.
```

---

## 3. RESUME PROMPT (paste when you come back, every time)

```
RESUME. Read in this order and nothing else for now:

1. The LAST CHECKPOINT block in PROGRESS.md (search from the bottom up).
2. The "Next action" line from that block.
3. `git branch --show-current` — confirm we are on the branch named in the checkpoint.
4. `git log --oneline -n 5` — confirm we are on the commit named in the checkpoint.
5. `git status` — must be clean. If not clean, show me the diff and stop.
6. `git fetch origin && git log HEAD..origin/main --oneline` — has main moved
   while I was away? If so, tell me — I may need to rebase.

Then output, in 10 lines or fewer:
- Last checkpoint timestamp
- Current branch
- Current phase
- Next action verbatim
- Open questions verbatim
- Whether main has new commits since last checkpoint (yes/no + count)
- A one-line plan for the next 3 steps

Wait for me to say "go" before writing any code. If git is not at the expected
commit, do not improvise — show me the divergence and wait.

Token budget for this resume: under 400 output tokens.
```

---

## Quick reference (pin this in your head)

| Moment | Action |
|---|---|
| First-ever session | KICKOFF prompt |
| Every time you stop | CHECKPOINT prompt |
| Every time you come back | RESUME prompt |
| Mid-session, 50+ turns | tell Claude Code: `/compact` |
| Mid-session, cost check | tell Claude Code: `/cost` |
| Task switch | tell Claude Code: `/clear`, then RESUME |
| Ready to share work | open a PR against `main`, never push to main directly |
