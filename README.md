# StudyBot — RAG Study Assistant for Moroccan Lycée

[![CI](https://github.com/killpathic/StudyBot/actions/workflows/ci.yml/badge.svg)](https://github.com/killpathic/StudyBot/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](./LICENSE)
[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![Made for MLOps coursework](https://img.shields.io/badge/scope-school%20MLOps%20project-orange.svg)](#what-it-explicitly-is-not)

A retrieval-augmented chatbot that answers student questions strictly from
uploaded course materials (PDF / DOCX). Built as a school **MLOps** project
end-to-end: ingestion, retrieval, scope guarding, two swappable LLM
backends, structured logging, Prometheus metrics, MLflow experiment
tracking, DVC for corpus + index versioning, and a switchable learned
scope classifier (similarity-threshold by default, retrainable classifier
behind a one-line `.env` flip).

## What it does

- Student picks **level** (Tronc Commun / 1ère Bac / 2ème Bac) and **branch**
  (Sciences Maths, PC, SVT, Lettres, Économie, plus the language subjects
  Arabe / Français / Anglais).
- Student asks a question in **French or Arabic**.
- StudyBot retrieves the top-k chunks from the indexed corpus for that
  (level, branch) pair, decides whether the question is in scope, and —
  if it is — calls an LLM (DeepSeek via NVIDIA NIM, or any
  OpenAI-compatible model via OpenRouter) to produce a grounded answer
  with citations.
- Off-scope, off-language, or no-good-context questions are **refused
  without ever calling the LLM**.

## What it explicitly is NOT

- Not a general chatbot. Refuses anything not in the indexed corpus.
- Not multilingual beyond FR / AR. English queries return a polite
  redirect in French.
- Not a tutor that invents examples — every claim must come from a
  retrieved chunk, and the citation panel shows exactly which page.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                              Browser / curl                              │
│              POST /ask {query, level, branch, model}                     │
└────────────────────────────────┬─────────────────────────────────────────┘
                                 │
                                 ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                       FastAPI app  (src/studybot/main.py)                │
│  ┌────────────────────────────────────────────────────────────────────┐  │
│  │             /ask handler  (src/studybot/api/ask.py)                │  │
│  │                                                                    │  │
│  │   1. detect_language(query)  ──► fr | ar | other                   │  │
│  │      └─ "other" → French redirect, NO LLM call ▶▶▶ refusal log     │  │
│  │                                                                    │  │
│  │   2. retriever.retrieve(query, level, branch, k)                   │  │
│  │            │                                                       │  │
│  │            ▼                                                       │  │
│  │      ┌─────────────────────┐    ┌──────────────────────────────┐   │  │
│  │      │  Embedder           │    │  ChromaStore                 │   │  │
│  │      │  sentence-          │    │  PersistentClient            │   │  │
│  │      │  transformers       ├───►│  collection per (level,branch)│  │  │
│  │      │  (MiniLM, FR+AR)    │    │  cosine space                 │  │  │
│  │      └─────────────────────┘    └───────────────┬──────────────┘   │  │
│  │                                                 │                  │  │
│  │   3. scope_guard.is_in_scope(query, chunks)  ◄──┘                  │  │
│  │      ├─ similarity strategy (ACTIVE)                               │  │
│  │      │     max(score) < threshold  →  in_scope=False               │  │
│  │      └─ classifier strategy (DORMANT, Phase 7 slot)                │  │
│  │            no model.pkl → NotTrainedError → HTTP 503               │  │
│  │                                                                    │  │
│  │      in_scope=False  →  refusal text (FR/AR), NO LLM call ▶▶▶ drift│  │
│  │                                                                    │  │
│  │   4. llm.complete(system_prompt + chunks + question)               │  │
│  │            ├─ DeepSeekClient  ► NVIDIA NIM   (deepseek-v4-flash)   │  │
│  │            └─ OpenAIClient    ► OpenRouter   (openai/gpt-4o-mini)  │  │
│  │                                                                    │  │
│  │   5. citations = unique (source, page) from retrieved chunks       │  │
│  │      (NEVER parsed from LLM output — anti-hallucination)           │  │
│  └────────────────────────────────────────────────────────────────────┘  │
│                                                                          │
│   /metrics  ─► Prometheus  (requests, latency, refusals, tokens)         │
│   /health   ─► liveness                                                  │
│   /docs     ─► OpenAPI                                                   │
└──────────────────────────────────────────────────────────────────────────┘

                ▲  every request emits:                  ▲
                │   • JSON line ►  data/logs/requests.jsonl
                │   • drift line ► data/logs/drift.jsonl  (if refused)
                │   • Prometheus counter / histogram updates
                │
┌───────────────┴──────────────────────────────────────────────────────────┐
│  OFFLINE PIPELINES  (DVC-managed)                                        │
│                                                                          │
│  data/pdfs/<level>/<branch>/<type>/*.{pdf,docx}                          │
│           │                                                              │
│           ▼   scripts/ingest_all.py  (reads data/pdfs/manifest.yaml)     │
│   ┌──────────────────────────────────────────────────────┐               │
│   │ ensure_pdf()                                          │              │
│   │   .pdf → passthrough                                  │              │
│   │   .docx → LibreOffice headless → cached pdf          │               │
│   ├──────────────────────────────────────────────────────┤               │
│   │ load_pdf  →  chunk_documents  →  embed  →  upsert    │               │
│   │ (pypdf)      (token-window,       (MiniLM)  (chroma) │               │
│   │              FR+AR langdetect,                       │               │
│   │              SHA-256 chunk ids)                      │               │
│   └──────────────────────────┬───────────────────────────┘               │
│                              ▼                                           │
│              data/chroma/  (per-(level, branch) collections)             │
│                              │                                           │
│                              ▼                                           │
│  MLflow run  ─►  ./mlruns                                                │
│    experiment "studybot-ingestion"                                       │
│      params: pdf_sha256, chunk_size, embedding_model, level, branch      │
│      metrics: pages_processed, chunks_total, chunks_new, duration        │
│      tags: git.sha, studybot.idempotent                                  │
│                                                                          │
│  scripts/evaluate.py  reads data/eval/eval_set.csv                       │
│    metrics: recall@1, recall@5, MRR                                      │
│    MLflow experiment "studybot-eval"                                     │
│                                                                          │
│  scripts/train_scope_classifier.py  (Phase 7, dormant)                   │
│    reads data/labels/scope_classifier.csv                                │
│    refuses to train with <50 rows                                        │
│    outputs: models/scope_classifier/model.pkl + metadata.json            │
│    MLflow experiment "studybot-scope-classifier"                         │
└──────────────────────────────────────────────────────────────────────────┘
```

### Three decisions worth knowing

1. **Cosine similarity, not L2.** Chroma collections are created with
   `hnsw:space=cosine` so a similarity threshold in `[0, 1]` is meaningful.
2. **Citations come from retrieved chunks, never the LLM output.** The LLM
   is *instructed* to cite, but the API returns a `citations` array
   derived from each chunk's metadata. Hallucinated citation strings have
   nowhere to land.
3. **Scope guard is a strategy slot.** `SimilarityThresholdGuard` is the
   default. `ClassifierGuard` (Phase 7) is fully wired but ships dormant:
   no labels → no model → `NotTrainedError` at the first `/ask` call →
   HTTP 503 with an actionable message.

---

## Stack

- **Python 3.11**, FastAPI, ChromaDB,
  `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`,
  pypdf, langdetect, pydantic-settings, PyYAML
- **MLflow** (local file backend), **DVC** (local remote), scikit-learn (dormant)
- pytest + httpx, Docker + docker-compose
- Pre-commit: ruff, ruff-format, bandit, detect-secrets, end-of-file fixer
- GitHub Actions for CI
- LibreOffice (host-side) for optional `.docx → .pdf` conversion at ingest

**CPU-only. No GPU. No Colab.**

---

## Repository structure

Every file the repo ships, with its role:

```
StudyBot/
├── README.md                       this file
├── CHECKLIST.md                    build phases + acceptance criteria (single source of truth)
├── PROMPTS.md                      Claude Code prompts maintainer uses
├── CONTRIBUTING.md                 branching, PR process, conventional commits, DVC docs
├── SECURITY.md                     vulnerability reporting policy
├── CODE_OF_CONDUCT.md              Contributor Covenant 2.1 (linked)
├── CLAUDE.md.template              public standing-rules template for Claude Code
│
├── Dockerfile                      multi-stage, python:3.11-slim, non-root user
├── docker-compose.yml              mounts ./data + ./mlruns; reads .env
├── .dockerignore                   excludes git, tests, mlruns, private files
├── .env.example                    every env var with safe defaults; no secrets
├── pyproject.toml                  ruff (line 100, py311) + pytest config
├── requirements.txt                pinned == versions
│
├── .gitignore                      excludes maintainer-private files, .env, DVC caches, etc.
├── .pre-commit-config.yaml         ruff + bandit + detect-secrets + EOF / whitespace
├── .secrets.baseline               detect-secrets known-clean baseline
│
├── .github/
│   ├── CODEOWNERS                  auto-review requests on sensitive paths
│   ├── dependabot.yml              monthly grouped github-actions + docker; pip routine bumps OFF
│   ├── pull_request_template.md    PR checklist (tests, ruff/bandit, CHECKLIST link, no secrets)
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   └── task.md                 references a CHECKLIST phase
│   └── workflows/
│       ├── ci.yml                  lint / test / security jobs on PR + main
│       └── required-files.yml      rejects PRs that touch maintainer-private files
│
├── .dvc/                           dvc init output (config + dvcignore)
├── .dvcignore
├── dvc.yaml                        single `ingest` stage (deps + outs declared)
├── dvc.lock                        recomputed by `dvc repro`; locks input hashes
│
├── docs/
│   └── retraining.md               trigger rule: recall@5<0.7 OR drift_rate>20%/week
│
├── data/                           DVC-tracked, mostly gitignored
│   ├── pdfs/
│   │   └── manifest.yaml           source of truth: file ↔ (level, branch, type)
│   │       (the actual *.pdf / *.docx files live under DVC, not git)
│   ├── eval/
│   │   └── eval_set.csv            (question, level, branch, expected_source, expected_page)
│   ├── labels/
│   │   └── scope_classifier.csv    5 example rows; schema demonstration only
│   └── logs/                       runtime-only — requests.jsonl + drift.jsonl
│
├── models/
│   └── scope_classifier/
│       ├── README.md               15-minute activation playbook for Phase 7
│       ├── model.pkl               (gitignored) appears only after training
│       └── metadata.json           (committable) provenance + training metrics
│
├── dvc-storage/                    local DVC remote (gitignored)
│
├── scripts/
│   ├── setup.sh                    one-shot contributor bootstrap (venv, deps, hooks, docker build)
│   ├── ingest.py                   CLI: ingest one PDF — `python scripts/ingest.py <pdf> --level=...`
│   ├── ingest_all.py               bulk ingest from manifest; `cmd` of the DVC ingest stage
│   ├── generate_eval_set.py        bootstrap data/eval/eval_set.csv from corpus chunks
│   ├── evaluate.py                 retrieval eval harness; recall@k + MRR + MLflow run
│   └── train_scope_classifier.py   Phase-7 trainer; refuses to train if <50 labeled rows
│
├── src/studybot/                   the package
│   ├── __init__.py
│   ├── main.py                     FastAPI app, lifespan, /health, /metrics, GET /
│   ├── config.py                   pydantic-settings; SecretStr API keys; validators
│   │
│   ├── ingestion/                  PDF/DOCX → chunks → vectors → Chroma
│   │   ├── document.py             Document + Chunk dataclasses
│   │   ├── converters.py           ensure_pdf() — passthrough + docx→pdf via LibreOffice
│   │   ├── loader.py               load_pdf() — validate, decrypt-if-empty-password, extract
│   │   ├── chunker.py              token-window chunker with overlap + langdetect
│   │   ├── embedder.py             lazy SentenceTransformer wrapper
│   │   ├── store.py                ChromaStore — collection per (level, branch), cosine space
│   │   └── pipeline.py             end-to-end ingest_pdf() orchestrator + IngestResult
│   │
│   ├── retrieval/
│   │   ├── types.py                RetrievedChunk(id, text, score, metadata)
│   │   └── retriever.py            Retriever.retrieve(query, level, branch, k)
│   │
│   ├── routing/                    scope guard strategies + i18n refusal messages
│   │   ├── scope_guard_base.py     ScopeVerdict + ScopeGuard Protocol + NotTrainedError
│   │   ├── scope_guard_similarity.py    ACTIVE — max(score) ≥ threshold
│   │   ├── scope_guard_classifier.py    DORMANT — Phase 7 prediction path
│   │   ├── scope_guard_factory.py       reads SCOPE_GUARD env → returns the right impl
│   │   ├── lang.py                 detect_language() → fr | ar | other
│   │   ├── messages_fr.py          refusal strings (low_similarity, off_topic, lang_redirect, …)
│   │   └── messages_ar.py          Arabic counterparts
│   │
│   ├── llm/                        OpenAI-SDK-compatible adapters
│   │   ├── base.py                 ChatMessage + LLMClient Protocol + LLMError
│   │   ├── openai.py               OpenAIClient (defaults to OpenRouter)
│   │   ├── deepseek.py             DeepSeekClient (defaults to NVIDIA NIM)
│   │   ├── factory.py              get_client(name, settings)
│   │   └── prompts.py              FR + AR system prompts; format_user_turn(query, chunks)
│   │
│   ├── api/                        HTTP surface
│   │   ├── schemas.py              AskRequest / AskResponse / Citation / ScopeVerdictOut
│   │   └── ask.py                  POST /ask handler — the deterministic pipeline
│   │
│   ├── monitoring/                 observability
│   │   ├── logging_setup.py        stdout + requests.jsonl + drift.jsonl handlers
│   │   ├── request_log.py          log_request / log_drift helpers
│   │   └── metrics.py              Prometheus counters + latency histogram
│   │
│   ├── mlops/
│   │   └── tracking.py             MLflow wrapper for ingestion runs (file backend)
│   │
│   └── web/
│       └── static/
│           ├── index.html          single-page UI (Tailwind via CDN, RTL for Arabic)
│           └── app.js              fetch /ask, render answer + citations + scope badge
│
└── tests/                          85+ tests; LLM + Chroma + LibreOffice all mocked
    ├── conftest.py                 autouse env fixture so Settings() loads in CI
    ├── test_api.py                 /health, settings load, secret masking
    ├── test_ingestion.py           loader / chunker / pipeline / store (incl. encrypted PDFs)
    ├── test_ingest_all.py          manifest validation in bulk CLI
    ├── test_converters.py          docx→pdf dispatch + cache + libreoffice errors
    ├── test_retrieval.py           cosine distance ↔ similarity, happy path
    ├── test_scope_guard_similarity.py    FR / AR in-scope, off-topic, threshold
    ├── test_scope_guard_classifier.py    Protocol contract, dormant + activated paths
    ├── test_train_scope_classifier.py    <50-row gate, ≥50-row writes artifacts
    ├── test_lang.py                fr / ar / other
    ├── test_prompts.py             system prompt language, citation instruction
    ├── test_llm_factory.py         backend routing, missing-key error
    ├── test_ask_api.py             /ask end-to-end with mocked LLMs
    ├── test_metrics_and_logs.py    /metrics endpoint, request + drift logs
    ├── test_evaluate.py            recall / MRR math on fixtures
    ├── test_mlops_tracking.py      MLflow ingestion runs persist params + metrics
    └── test_web_ui.py              GET /, form controls present, /static/app.js reachable
```

---

## Quick start

```bash
git clone https://github.com/killpathic/StudyBot.git
cd StudyBot
./scripts/setup.sh                  # venv, deps, pre-commit hooks, docker build
cp .env.example .env                # then fill in DEEPSEEK_API_KEY and/or OPENAI_API_KEY
docker compose up                   # serves on :8000
curl http://localhost:8000/health
```

Open http://localhost:8000 — pick level / branch / model, ask a question
in French or Arabic.

### Running without Docker (faster on the maintainer's laptop)

```bash
PYTHONPATH=src python -m uvicorn studybot.main:app --host 127.0.0.1 --port 8000
```

### Adding documents (bring your own corpus)

The public repo ships only two tiny synthetic samples under
`data/pdfs/_sample/` so the demo works on a fresh clone. Real lesson
content is not redistributable. To run StudyBot against your own corpus:

1. Drop `.pdf` or `.docx` files under
   `data/pdfs/<level>/<branch>/<type>/`.
2. List each in `data/pdfs/manifest.yaml`.
3. `dvc repro ingest` — rebuilds the Chroma index (append-only, safe
   to re-run).
4. `dvc push` — replicates to the local DVC remote.

See [`data/pdfs/README.md`](./data/pdfs/README.md) for the full folder
convention and the `_sample/` overview, and
[`CONTRIBUTING.md`](./CONTRIBUTING.md) for the full DVC workflow.

### Activating the learned scope classifier (Phase 7)

The repository ships a seeded label set (`data/labels/scope_classifier.csv`,
50 rows balanced FR/AR · in/out of scope) tied to the current corpus. The
trained `model.pkl` is gitignored — every contributor trains it locally so
the artifact stays in sync with the corpus they have.

```bash
PYTHONPATH=src python scripts/train_scope_classifier.py
# logs to MLflow experiment "studybot-scope-classifier"
# writes models/scope_classifier/{model.pkl, metadata.json}

# then flip the guard in your local .env
SCOPE_GUARD=classifier
```

`metadata.json` (committable) records the embedding model SHA, label-set size,
and holdout accuracy/F1 so the trained state is auditable even though the
binary blob isn't versioned in Git.

When the corpus changes, the labels need to be revised and the classifier
retrained — that's the **drift → relabel → retrain** loop this project is
designed to demonstrate.

---

## MLOps surfaces

| Surface | URL / file |
|---|---|
| Web UI | http://localhost:8000/ |
| OpenAPI / Swagger | http://localhost:8000/docs |
| Health | http://localhost:8000/health |
| **Prometheus metrics** | http://localhost:8000/metrics |
| **Structured request log** | `data/logs/requests.jsonl` |
| **Drift log** (out-of-scope) | `data/logs/drift.jsonl` |
| **MLflow UI** | `mlflow ui --backend-store-uri ./mlruns` → http://localhost:5000 |
| **Eval harness** | `python scripts/evaluate.py --k 5 --threshold 0.7` |
| **Automated eval** | `dvc repro eval` (re-runs when index/eval-set/retrieval code change) |
| **Eval metrics** | `dvc metrics show` → `data/eval/metrics.json` (recall@1, recall@5, MRR) |
| **DVC pipeline** | `dvc dag`, `dvc status`, `dvc repro` (chains ingest → eval) |
| **Scope classifier (Phase 7)** | `python scripts/train_scope_classifier.py` → `models/scope_classifier/metadata.json` |
| **Retraining trigger** | [`docs/retraining.md`](./docs/retraining.md) |

---

## Roadmap

- **Phase 8 — Drop-and-forget ingestion** *(planned, spec only)*:
  watchdog daemon that auto-syncs `manifest.yaml` and triggers
  `dvc repro` when a PDF or DOCX lands in the corpus tree, with
  MLflow tagging and drift-aware classifier alerts. See
  [`docs/phase-8-auto-ingest.md`](./docs/phase-8-auto-ingest.md)
  for the full plan, PR sequence, and acceptance criteria.

---

## Contributing

**Please read [`CONTRIBUTING.md`](./CONTRIBUTING.md) before opening a PR.**
Short version:

1. Pick or open an issue.
2. Branch from `main`: `git checkout -b <type>/<short-name>`.
3. Code. Add tests for new logic.
4. Before pushing: `pre-commit run --all-files` and `pytest -q` must pass.
5. Open a PR against `main`. Fill in the template. CI must be green.
6. Wait for review from a maintainer (`@killpathic`).

You cannot push directly to `main`. This applies to the maintainers too —
all changes land via PR.

## Authority & moderation

- **`main`** is the only long-lived branch. PRs only.
- **Required CI checks**: `lint`, `test`, `security`, `forbid maintainer-private files`.
- **CODEOWNERS** auto-requests review for `.github/`, `SECURITY.md`,
  `CHECKLIST.md`, `README.md`, `src/studybot/config.py`, and
  `src/studybot/routing/`.
- **Issue + PR templates** keep discussions structured.
- **Maintainer**: `@killpathic` (architecture, merges, releases).

## License

StudyBot is published under the
[**GNU Affero General Public License v3.0**](./LICENSE) (`AGPL-3.0-or-later`).

If you run a modified version as a network service, AGPLv3 §13 requires
you to publish your full source code to every user of that service. See
[`LEGAL.md`](./LEGAL.md) for the jurisdiction anchor (Casablanca,
Morocco), the **commercial-licensing** opt-out path for proprietary use,
and the **Contributor License Agreement** that every external pull
request must sign before merge.

The AGPLv3 license covers the **code** and the two synthetic sample
documents under `data/pdfs/_sample/`. It does **not** apply to any
third-party documents (PDF/DOCX) a user places under `data/pdfs/`.

## Changelog

See [`CHANGELOG.md`](./CHANGELOG.md) for the per-release record. Latest
release: **v0.1.0** (2026-06-17).
