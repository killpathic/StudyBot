# CHECKLIST — StudyBot Build Phases

Single source of truth for what is done. The maintainer (Walid) is the only
one who edits this file. Contributors propose changes via PR.

Acceptance rule: a task is **done** only when its acceptance check passes
AND a green commit exists on `main` (via PR).

**Track A (Option A — MLOps tooling) is the spine: Phases 0–6.**
**Track B (Option B — scope classifier) is Phase 7: scaffolded only, dormant.**
**Phase 0.5 sets up GitHub governance before any feature work.**

---

## Phase 0 — Scaffolding & Security baseline

**Goal:** clean repo, Docker builds, pre-commit hooks block bad commits.

- [ ] `CLAUDE.md.template` exists at the repo root (the actual `CLAUDE.md` is private and gitignored).
- [ ] Repo structure matches the tree in `README.md`.
- [ ] `.gitignore` excludes: `.env`, `data/pdfs/`, `data/chroma/`, `mlruns/`, `__pycache__/`, `.venv/`, `*.pyc`, `.pytest_cache/`, `.ruff_cache/`, `models/scope_classifier/*.pkl`, **and the private maintainer files**: `PROGRESS.md`, `CLAUDE.md`, `.studybot-local/`.
- [ ] `.dockerignore` excludes the same plus `.git/`, `tests/`, `*.md`, `mlruns/`.
- [ ] `.env.example` lists every env var (no values), including `SCOPE_GUARD=similarity`.
- [ ] `requirements.txt` is fully pinned (`==`, not `>=`).
- [ ] `pyproject.toml` configures ruff (line length 100, target py311).
- [ ] `.pre-commit-config.yaml` has: ruff, bandit, detect-secrets, end-of-file-fixer, trailing-whitespace.
- [ ] `Dockerfile` is multi-stage, non-root user, slim base.
- [ ] `docker-compose.yml` mounts `./data` and `./mlruns` as volumes, reads `.env`.
- [ ] `SECURITY.md` stub exists.
- [ ] `scripts/setup.sh` exists: one-shot setup for new contributors (venv, deps, pre-commit install, docker build).

**Acceptance:**
- `./scripts/setup.sh` succeeds on a fresh clone.
- `docker compose build` succeeds.
- `pre-commit run --all-files` passes.
- First commit tagged `chore: phase 0 scaffold`.

---

## Phase 0.5 — GitHub governance & contributor workflow

**Goal:** the repo is safe to share with a contributor. `main` is protected.
Contributor experience is smooth. Maintainer authority is enforced by GitHub
rules, not social pressure.

- [ ] `CONTRIBUTING.md` exists: branching model, PR process, commit conventions,
  how to run tests, how to add a dependency.
- [ ] `CODE_OF_CONDUCT.md` exists (Contributor Covenant is fine).
- [ ] `CODEOWNERS` at `.github/CODEOWNERS`:
  - `* @walid` (default reviewer for everything)
  - `/.github/ @walid` (CI changes need maintainer review)
  - `/SECURITY.md @walid`
  - `/CHECKLIST.md @walid`
  - `/README.md @walid`
  - `/src/studybot/config.py @walid` (config schema)
  - `/src/studybot/routing/ @walid` (scope guard — security-relevant)
- [ ] `.github/pull_request_template.md` with checklist: tests pass, ruff/bandit clean, CHECKLIST item linked, no secrets, breaking changes flagged.
- [ ] `.github/ISSUE_TEMPLATE/bug_report.md`
- [ ] `.github/ISSUE_TEMPLATE/feature_request.md`
- [ ] `.github/ISSUE_TEMPLATE/task.md` (linked to a CHECKLIST phase)
- [ ] `.github/workflows/ci.yml`: runs ruff + bandit + pytest + secret-scan on every PR.
- [ ] `.github/workflows/required-files.yml`: fails the PR if any of `PROGRESS.md`, `CLAUDE.md`, `.env`, `mlruns/`, `data/pdfs/` were added to the index (defense-in-depth — the .gitignore is the first line, this is the safety net).
- [ ] `.github/dependabot.yml`: weekly dependency PRs grouped per ecosystem.

### GitHub repo settings (configure in the GitHub UI — document them here)

These are done in the **Settings** tab of the repo, not in code:

- [ ] **Branch protection rule for `main`**:
  - Require a pull request before merging.
  - Require approvals: 1.
  - Dismiss stale approvals when new commits are pushed.
  - Require review from Code Owners.
  - Require status checks to pass: `ci / lint`, `ci / test`, `ci / security`.
  - Require branches to be up to date before merging.
  - Require conversation resolution before merging.
  - **Do not allow bypassing the above settings** (this applies the rule to the maintainer too — important).
  - Restrict who can push to matching branches: nobody. PRs only.
- [ ] **Default branch**: `main`.
- [ ] **Collaborators & teams**: friend added as `Write` role (not Admin).
- [ ] **Tag protection**: protect tags matching `v*` (releases require maintainer).
- [ ] **Actions permissions**: read + write for `GITHUB_TOKEN`, no third-party actions outside an allowlist.
- [ ] **Secret scanning + push protection**: enabled.
- [ ] **Dependency review**: enabled.

**Acceptance:**
- A test PR from any account (including the maintainer's) cannot merge without CI green + 1 review.
- A test PR that tries to add `PROGRESS.md` to the index fails CI.
- The contributor (friend) clones, runs `./scripts/setup.sh`, runs the tests, and opens a "hello world" PR successfully — measured as the smoke test for Phase 0.5.

---

## Phase 1 — Config & app skeleton

**Goal:** FastAPI app starts, returns `/health`, loads config from `.env`.

- [ ] `src/studybot/config.py` uses `pydantic-settings`, validates required keys
  (LLM keys, `SCOPE_GUARD`, paths, thresholds).
- [ ] `src/studybot/main.py` creates the FastAPI app, adds `/health` endpoint.
- [ ] Startup logs the loaded config WITH SECRETS MASKED.
- [ ] `tests/test_api.py::test_health` returns 200 and `{"status": "ok"}`.
- [ ] `docker compose up` serves on port 8000.

**Acceptance:**
- `curl http://localhost:8000/health` returns 200.
- `pytest -q` passes.
- No API keys appear in stdout/stderr.

---

## Phase 2 — PDF ingestion pipeline

**Goal:** drop a PDF into `data/pdfs/`, get chunks indexed in ChromaDB.

- [ ] `ingestion/loader.py`: `load_pdf(path) -> list[Document]` using pypdf.
- [ ] `ingestion/chunker.py`: split by ~500 tokens with 50-token overlap.
  Preserve metadata: `source`, `page`, `level`, `branch`, `lang`.
- [ ] `ingestion/embedder.py`: wraps `paraphrase-multilingual-MiniLM-L12-v2`.
  Lazy-loaded, cached.
- [ ] `ingestion/store.py`: ChromaDB persistent client at `./data/chroma`.
  One collection per `(level, branch)` pair.
- [ ] CLI: `python scripts/ingest.py <pdf-path> --level=... --branch=...`.
- [ ] Reject: non-PDF, >50MB, >500 pages, encrypted PDFs.

**Acceptance:**
- Ingesting a sample PDF creates a collection and inserts N>0 chunks.
- Re-ingesting the same file is idempotent (dedupe by content hash).
- `tests/test_ingestion.py` covers: happy path, oversized, non-PDF, idempotency.

---

## Phase 2.5 — MLflow tracking for ingestion

**Goal:** every ingestion run is a tracked MLflow experiment.

- [ ] `mlops/tracking.py`: thin wrapper around MLflow with local file backend (`./mlruns`). No server.
- [ ] Ingestion CLI logs params (chunk size, overlap, embedding model, pdf hash) and metrics (chunks_created, pages_processed, duration_seconds).
- [ ] Each run is tagged with the git commit SHA.
- [ ] `mlruns/` is volume-mounted in Docker.

**Acceptance:**
- `mlflow ui` (run on host) shows the ingestion runs.
- A second ingestion of the same PDF logs a new run with `idempotent=true`.

---

## Phase 3 — Retrieval + scope guard (Track A active)

**Goal:** given a query, return top-k chunks OR a scope refusal. Strategy
pattern in place from the start.

- [ ] `retrieval/retriever.py`: `retrieve(query, level, branch, k=5)` returns `list[Chunk]` with scores.
- [ ] `routing/scope_guard_base.py`: `ScopeGuard` Protocol with `is_in_scope(query: str, top_chunks: list[Chunk]) -> ScopeVerdict`.
- [ ] `routing/scope_guard_similarity.py`: implements the Protocol. Rule: if max similarity < threshold (config, default 0.35), `ScopeVerdict(in_scope=False, reason="low_similarity")`.
- [ ] `routing/scope_guard_factory.py`: reads `SCOPE_GUARD` env var. `similarity` → `SimilarityThresholdGuard`. `classifier` → `ClassifierGuard` (which raises `NotTrainedError` until Phase 7's training is done). Default: `similarity`.
- [ ] `routing/lang.py`: `detect_language(text) -> 'fr' | 'ar' | 'other'`.
- [ ] Refusal messages stored in `routing/messages_fr.py` and `messages_ar.py`.

**Acceptance:**
- `tests/test_scope_guard_similarity.py` covers:
  - in-scope FR question → `in_scope=True`
  - in-scope AR question → `in_scope=True`
  - off-topic question ("recipe for tagine") → `in_scope=False`
  - English question → language refusal
- Threshold read from config, not hardcoded.
- Setting `SCOPE_GUARD=classifier` with no trained model: app starts, first `/ask` returns 503 with clear "scope classifier not trained" message (does NOT crash).

---

## Phase 3.5 — DVC versioning of corpus + index

**Goal:** corpus and ChromaDB index are reproducible artifacts.

- [ ] `dvc init` and `.dvc/` committed.
- [ ] `data/pdfs/` and `data/chroma/` tracked by DVC, ignored by git.
- [ ] `dvc.yaml` defines an `ingest` stage: inputs = PDFs + chunker config, outputs = ChromaDB collection.
- [ ] Local DVC remote at `./dvc-storage` (no cloud needed).
- [ ] `CONTRIBUTING.md` documents `dvc repro` and `dvc push` for the local remote.

**Acceptance:**
- `dvc repro ingest` rebuilds the index from scratch in a clean clone.
- `dvc status` clean after a fresh ingest.

---

## Phase 4 — LLM adapters + answer generation

**Goal:** given chunks + question, produce a grounded answer in the right language.

- [ ] `llm/base.py`: `LLMClient` Protocol with `complete(messages, **kw) -> str`.
- [ ] `llm/deepseek.py`: adapter using DeepSeek API.
- [ ] `llm/openai.py`: adapter using OpenAI API.
- [ ] `llm/factory.py`: `get_client(name: Literal["deepseek","openai"])`.
- [ ] `llm/prompts.py`: system prompts in FR and AR, with citation instruction.
- [ ] Answer must include `[source: filename, page N]` after each claim.
- [ ] `/ask` endpoint: `{query, level, branch, model}` → `{answer, citations, lang, model_used, scope_verdict}`.

**Acceptance:**
- `tests/test_api.py::test_ask_grounded` mocks both LLM clients and asserts:
  - correct prompt language
  - citations are present
  - off-scope question returns refusal WITHOUT calling the LLM
  - language detection routes correctly
- Switching the `model` field hits the right adapter (verified by mock spy).

---

## Phase 5 — Minimal web UI

**Goal:** a single HTML page so a student can actually use it.

- [ ] Static HTML/JS served by FastAPI at `/`.
- [ ] Form: level dropdown, branch dropdown, model dropdown, textarea, submit.
- [ ] Renders answer + citations.
- [ ] Mobile-friendly (Tailwind via CDN).
- [ ] RTL support for Arabic answers.

**Acceptance:**
- Manual smoke test: FR and AR questions via the UI, grounded answer with citations.

---

## Phase 6 — MLOps observability + evaluation + CI

**Goal:** the project earns its MLOps name.

- [ ] **Structured logging**: JSON per request — timestamp, level/branch, model, latency_ms, tokens_in/out, scope_verdict, language. To stdout AND `./data/logs/requests.jsonl`.
- [ ] **Prometheus metrics**: `/metrics` endpoint with request count, latency histogram, refusal rate (by reason), tokens per request.
- [ ] **Evaluation harness**: `scripts/evaluate.py` reads `data/eval/eval_set.csv` (columns: `question, level, branch, expected_source, expected_page`), runs retrieval, computes recall@1, recall@5, MRR. Logs to MLflow. Starter eval set: 20 hand-written rows.
- [ ] **CI eval**: the existing `ci.yml` adds an eval step in mock-LLM mode and fails if recall@5 < 0.5.
- [ ] **Drift log**: requests with `scope_verdict.in_scope=False` logged to `./data/logs/drift.jsonl`.
- [ ] **Retraining trigger doc**: `docs/retraining.md` with the documented rule (recall@5 < 0.7 OR drift_rate > 20%/week → re-chunk + re-embed).

**Acceptance:**
- CI green on `main`.
- `python scripts/evaluate.py` prints metrics and they appear in `mlflow ui`.
- README shows screenshots of the metrics endpoint and an MLflow run.

---

## Phase 7 — Scope classifier scaffold (Track B, DORMANT)

**Goal:** infrastructure for a learned scope classifier exists. Ships off-by-default. Activation requires only labels + one command.

- [ ] `routing/scope_guard_classifier.py`: `ClassifierGuard` implements the `ScopeGuard` Protocol. On init, attempts to load `models/scope_classifier/model.pkl`. If missing, `self.trained = False`; `is_in_scope` raises `NotTrainedError` (caught in the API layer, returns clear 503 with: "Classifier-based scope guard is enabled in config but no model has been trained. Run `python scripts/train_scope_classifier.py` or switch `SCOPE_GUARD=similarity`.").
- [ ] `data/labels/scope_classifier.csv`: header row + 5 example rows with schema: `query, in_scope (0|1), level, branch, lang, note`.
- [ ] `scripts/train_scope_classifier.py`: end-to-end — loads CSV, embeds queries with the retrieval embedding model, trains `LogisticRegression` (binary), saves `model.pkl` + `metadata.json` (training date, row count, accuracy, F1, embedding model SHA), logs to MLflow.
- [ ] If the CSV has fewer than 50 rows, the script exits with: "Need at least 50 labeled rows to train. Currently have N. See data/labels/scope_classifier.csv".
- [ ] `models/scope_classifier/README.md`: explains how to populate the CSV, run training, flip the config flag.
- [ ] `tests/test_scope_guard_classifier.py`:
  - **contract test**: `ClassifierGuard` satisfies the `ScopeGuard` Protocol.
  - **untrained behavior**: no model file → `is_in_scope` raises `NotTrainedError`.
  - **API integration**: `SCOPE_GUARD=classifier` + no model → `/ask` returns 503 with documented message.
  - **trained behavior** (mocked): fake trained model → sensible verdicts.

**Acceptance:**
- Default config (`SCOPE_GUARD=similarity`): all tests pass, app behaves identically to pre-Phase-7.
- Flip to `SCOPE_GUARD=classifier` with no model: app starts, `/ask` returns 503 + clear message.
- Running `python scripts/train_scope_classifier.py` on a 5-row CSV: "need 50 rows" message.
- Whole demo path documented in `models/scope_classifier/README.md` — a future maintainer can activate it in 15 minutes given labels.

---

## Phase 8 — Stretch goals

- [ ] Dual-model consensus: same prompt to DeepSeek + OpenAI, flag disagreements.
- [ ] Prod Dockerfile (no dev deps, smaller image).
- [ ] Rate limiting on `/ask` per IP.
- [ ] Admin endpoint to list collections / clear cache.
- [ ] Better evaluation: BLEU/ROUGE with reference answers.
- [ ] Auto-detect level/branch from a sample question.

---

## Cross-cutting rules (apply to every phase)

- All changes go through PRs against `main`. No exceptions, including the maintainer.
- Before opening a PR: `pre-commit run --all-files` and `pytest -q` must pass locally.
- CI must be green before merge. Merging is the maintainer's call.
- Every commit is a conventional commit. Squash-merge on PR close.
- No new dependency without a comment in the PR: why, size, license, last-release date.
- Secrets only in `.env`. `detect-secrets` + GitHub push protection enforce this.
- Track B (Phase 7) is **scaffolded, not trained**. Do not generate fake labels. Do not pretend the classifier works. The honest design is "wired and dormant".
