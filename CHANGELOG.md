# Changelog

All notable changes to StudyBot will be recorded here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- **Relicensed** the project from `MIT OR Apache-2.0` (v0.1.0) to
  `AGPL-3.0-or-later`. Forks of v0.1.0 and prior remain available under
  the original dual license; **all commits after this change** are
  AGPLv3. See [`LEGAL.md`](./LEGAL.md) for the jurisdiction anchor and
  the commercial-licensing path.

### Added

- [`LEGAL.md`](./LEGAL.md) — jurisdiction (Casablanca, Morocco),
  commercial-license contact, CLA pointer, corpus carve-out, trademark
  reservation.
- [`.github/CONTRIBUTORS_AGREEMENT.md`](./.github/CONTRIBUTORS_AGREEMENT.md) —
  CLA v1.0 text. Required for every external contribution.
- `.github/workflows/cla.yml` — CLA Assistant Lite workflow enforces
  signature on every PR (allowlisted: maintainer, Dependabot).

## [0.1.0] — 2026-06-17

First public release. The system is feature-complete for the school
soutenance and runs on a fresh clone with the synthetic sample corpus.

### Added

- **Ingestion pipeline** — PDF + DOCX loaders, deterministic chunking
  (500-char windows, 50-char overlap), sentence-transformers multilingual
  embeddings (`paraphrase-multilingual-MiniLM-L12-v2`), ChromaDB
  cosine-space store (append-only by SHA-256 of chunks). DOCX is
  auto-converted at ingest time via LibreOffice.
- **Retrieval + scope guard** — top-k nearest-neighbour retrieval with
  per-`(level, branch)` collections, two swappable scope guards:
  `similarity` (default, cosine-threshold) and `classifier` (sklearn
  LogisticRegression on embeddings, retrainable per corpus).
- **LLM backends** — DeepSeek via NVIDIA NIM (default) and any
  OpenAI-compatible model via OpenRouter, both behind the same
  `BaseLLMClient`.
- **Language routing** — French/Arabic queries answered; everything
  else gets a polite French redirect with no LLM call.
- **FastAPI app** — `/ask`, `/health`, `/metrics`, plus a minimal web
  UI at `/` for level/branch/model selection.
- **Observability** — `python-json-logger` structured logs
  (`requests.jsonl` + `drift.jsonl`), Prometheus metrics
  (request count, latency, refusal reasons).
- **MLflow tracking** — three experiments
  (`studybot-ingestion`, `studybot-eval`, `studybot-scope-classifier`)
  with runs, params, metrics, and model artefacts.
- **DVC pipeline** — `ingest` and `eval` stages with explicit deps;
  `dvc repro eval` writes `data/eval/metrics.json` (recall@1, recall@k,
  MRR).
- **Scope classifier (Phase 7)** — full training script
  (`scripts/train_scope_classifier.py`) on a 50-row hand-curated
  bilingual label set tied to the corpus. `model.pkl` is gitignored
  (per-contributor); `metadata.json` is committable (embedding model
  SHA + metrics provenance).
- **Phase 8 spec** — `docs/phase-8-auto-ingest.md` describes the
  planned drop-and-forget watchdog daemon (not implemented).
- **Synthetic sample corpus** — two original works under
  `data/pdfs/_sample/` (English "to be" PDF, Arabic الحال DOCX) so
  the demo works on a fresh clone with no real corpus.
- **Dual licensing** — `LICENSE-MIT` + `LICENSE-APACHE` with
  `SPDX-License-Identifier: MIT OR Apache-2.0`.
- **Docker image** — multi-stage Dockerfile, non-root `app` user.
  Published as `ghcr.io/killpathic/studybot:v0.1.0` and `:latest` on
  release.

### Security

- `detect-secrets` pre-commit hook with maintained baseline.
- `bandit -r src/ -ll` enforced in CI.
- `data/pdfs/` is gitignored except for `manifest.yaml`, the BYO
  `README.md`, `.gitkeep`, and the `_sample/` subtree — so dropping a
  real lesson PDF locally cannot accidentally ship it.
- `PROGRESS.md`, `CLAUDE.md`, `.env`, `mlruns/`, `data/chroma/`, and
  `models/scope_classifier/*.pkl` are gitignored; a `required-files`
  CI check fails any PR that adds or modifies them.

### Known limitations

- Drop-and-forget auto-ingestion is specified but not implemented
  (Phase 8 — see roadmap).
- Eval set on the public repo is sample-aligned (5 questions). For
  meaningful recall numbers, ship your own eval set tied to your
  corpus.

[Unreleased]: https://github.com/killpathic/StudyBot/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/killpathic/StudyBot/releases/tag/v0.1.0
