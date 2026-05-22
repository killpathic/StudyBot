# Phase 8 — Drop-and-forget ingestion (planned)

**Status:** specified, not implemented.

Phase 8 closes the last manual step in the StudyBot MLOps loop: today,
adding a document still requires editing `data/pdfs/manifest.yaml` and
running `dvc repro ingest`. Phase 8 reduces this to a single action —
**dropping the file into the right folder** — and lets the system
ingest, re-evaluate, and log the run on its own.

## What honest "auto" means here

The retrieval-side (Chroma) is **append-only by SHA-256 of chunks**, and
the scope classifier retrains from the full label CSV. So:

- Adding documents **cannot make the system forget** what it already
  knew.
- It does **not** make the LLM smarter (the LLM is a frozen API call).
- It widens **retrieval coverage**, which reduces unjustified refusals
  if and only if the new documents are relevant to common queries.

Phase 8 is about removing manual orchestration, not about online
learning. The model itself does not train on user prompts.

## In scope

1. **Auto-manifest from filesystem convention.** A script walks
   `data/pdfs/<level>/<branch>/<type>/*.{pdf,docx}` and reconciles
   `data/pdfs/manifest.yaml` to the contents on disk. New files appear;
   missing files are flagged (not silently dropped).
2. **Auto-ingest daemon.** A `watchdog`-based process watches
   `data/pdfs/` and triggers `dvc repro ingest` (which cascades to
   `eval`) when a new file lands. Idempotent — re-runs are safe.
3. **MLflow tagging.** Every auto-triggered run is logged with
   `tags.studybot.trigger = "watchdog"` + the SHA of the new file +
   the git commit, so the reproducibility contract holds.
4. **Operator helper.** New `./.studybot-local/demo watch` command
   that starts/stops the daemon and tails its log.
5. **Drift-aware classifier handling.** When a new file lands in a
   `(level, branch)` pair that has zero `in_scope=1` rows in
   `data/labels/scope_classifier.csv`, the daemon **does not retrain**
   the classifier. It writes a clear warning to
   `data/logs/auto_ingest.jsonl` asking the operator to add labels.
   Optionally, it can fall back to `SCOPE_GUARD=similarity` via env
   override so the system stays usable.

## Explicitly out of scope

- **Auto-generating scope labels.** The CLAUDE.md no-synthetic-labels
  rule still holds. Phase 8 alerts the operator; the operator labels.
- **Auto-deleting Chroma entries** when a PDF is removed. Append-only
  is a feature, not a bug: re-running ingest after a manual `dvc gc`
  is the explicit path.
- **Online learning** of the embedder or classifier from `/ask` traffic.
  Drift is collected (already done), but acting on it stays manual.
- **GitHub Actions integration.** The DVC remote is local-only by
  design; CI cannot ingest. Out of scope for a school project.

## Proposed PR sequence

### PR A — `feat(ingest): auto-manifest from filesystem convention`

- New `scripts/sync_manifest.py` that walks `data/pdfs/` and rewrites
  `manifest.yaml` deterministically (sorted entries, stable order).
- Refuses to remove an existing manifest entry whose file is gone —
  prints a diff and exits non-zero. Operator runs `--prune` to confirm.
- New test `tests/test_sync_manifest.py` with a fake tree fixture.
- Zero new dependencies (uses `pathlib` + `yaml` already in deps).
- Useful even without the daemon — eliminates the "edit YAML by hand"
  step.

### PR B — `feat(ops): watchdog daemon for auto-ingest`

- New dependency: `watchdog` (~1 MB, MIT, actively maintained).
- New module `src/studybot/ops/auto_ingest.py` with a `Daemon` class
  that wraps `watchdog.observers.Observer`.
- Debounce window (default 5 s) so a multi-file drop triggers one run,
  not N.
- On event: run `scripts/sync_manifest.py` → `dvc repro ingest` →
  log to `data/logs/auto_ingest.jsonl` with structured fields
  (`event`, `files`, `dvc_lock_sha`, `mlflow_run_id`, `duration_ms`).
- New `./.studybot-local/demo watch` command.
- New test `tests/test_auto_ingest_daemon.py` using `tmp_path` and a
  mocked `Observer` (no real filesystem watching in CI).

### PR C — `docs(phase-8): retire the dormant warnings + update slide 9`

- Once A + B ship, README "Adding documents" reduces to:
  > Drop the file under `data/pdfs/<level>/<branch>/<type>/`. The
  > `watch` daemon does the rest.
- Architecture diagram updated to show the daemon in the offline
  pipelines box.
- Phase 8 marked complete in this doc.

## Acceptance criteria

Phase 8 is done when:

1. `./.studybot-local/demo watch` starts a daemon that survives Ctrl-C
   cleanly via the same trap pattern as `demo logs`.
2. Dropping a PDF or DOCX into the right folder produces, with no
   further input, a new entry in `manifest.yaml`, a new MLflow
   ingestion run, and an updated `data/eval/metrics.json`.
3. Dropping into a `(level, branch)` with no positive labels produces
   a clear warning in `data/logs/auto_ingest.jsonl` — and does **not**
   silently retrain the classifier.
4. `pytest -q`, `ruff check .`, `bandit -r src/ -ll`, and
   `pre-commit run --all-files` all stay green.

## Why this is Phase 8 and not Phase 7.5

Phase 7 was about wiring the classifier slot. Phase 8 is about
**closing the operator loop** so the MLOps story becomes:

> document drops → index updates → eval re-runs → classifier alerts
> for new branches → operator labels → classifier retrains.

Each link is automatic except the one that requires human judgement.
That's the honest line in the sand for a school MLOps project.
