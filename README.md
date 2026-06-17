<!-- ╔══════════════════════════════════════════════════════════════════════╗
     ║  StudyBot — RAG Study Assistant for Moroccan Lycée                    ║
     ║  README is hand-tuned for both GitHub and social previews.            ║
     ║  If you remove the centered HTML you also lose the hero banner.       ║
     ╚══════════════════════════════════════════════════════════════════════╝ -->

<div align="center">

<a href="https://github.com/killpathic/StudyBot">
  <img alt="StudyBot — RAG Study Assistant" src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12&height=200&section=header&text=StudyBot&fontSize=72&fontAlignY=36&fontColor=ffffff&desc=RAG%20study%20assistant%20%C2%B7%20FR%20%2B%20AR%20%C2%B7%20MLOps%20end-to-end&descAlignY=58&descSize=17" />
</a>

<p>
  <a href="https://github.com/killpathic/StudyBot/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/killpathic/StudyBot/ci.yml?branch=main&style=for-the-badge&label=CI&logo=githubactions&logoColor=white&color=22c55e" /></a>
  <a href="https://github.com/killpathic/StudyBot/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/killpathic/StudyBot?style=for-the-badge&label=release&logo=semanticrelease&logoColor=white&color=8b5cf6" /></a>
  <a href="./LICENSE"><img alt="License: AGPL-3.0" src="https://img.shields.io/badge/license-AGPL--3.0-blue?style=for-the-badge&logo=gnu&logoColor=white" /></a>
  <a href="https://www.python.org/downloads/release/python-3110/"><img alt="Python 3.11" src="https://img.shields.io/badge/python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white" /></a>
  <a href="https://github.com/killpathic/StudyBot/pkgs/container/studybot"><img alt="GHCR" src="https://img.shields.io/badge/ghcr.io-studybot-0db7ed?style=for-the-badge&logo=docker&logoColor=white" /></a>
</p>

<p>
  <img alt="typing" src="https://readme-typing-svg.demolab.com/?lines=Ask+in+French+or+Arabic.;Answers+from+your+own+PDFs.;Refuses+everything+else.&font=Fira%20Code&size=22&duration=2200&pause=900&color=8B5CF6&background=00000000&center=true&width=820&height=46" />
</p>

<p>
  <a href="#-quick-start">Quick start</a>
  &nbsp;·&nbsp; <a href="#-the-mlops-process-flow">MLOps flow</a>
  &nbsp;·&nbsp; <a href="#-screenshots">Screenshots</a>
  &nbsp;·&nbsp; <a href="#-architecture">Architecture</a>
  &nbsp;·&nbsp; <a href="#-mlops-surfaces">Observability</a>
  &nbsp;·&nbsp; <a href="#-license">License</a>
</p>

</div>

---

## ✨ What is StudyBot?

A retrieval-augmented chatbot that answers Moroccan lycée students from
**their own** course materials (PDF / DOCX) in **French and Arabic**, and
refuses everything else — without ever calling an LLM. Built as a school
**MLOps** project end-to-end:

> 🧩 ingestion · 🔎 retrieval · 🛡️ scope guarding · 🤖 swappable LLM
> backends · 📊 structured logs · 📈 Prometheus metrics · 🧪 MLflow
> experiment tracking · 🗂️ DVC for corpus + index versioning · 🧠 a
> switchable learned scope classifier

<div align="center">

| Picks | Does | Refuses |
| :---: | :---: | :---: |
| Level<br/>`Tronc Commun · 1bac · 2bac` | Retrieves top-k chunks from<br/>the indexed `(level, branch)` corpus | Off-topic / off-corpus queries |
| Branch<br/>`sm · pc · svt · lettres · économie`<br/>`arabe · français · anglais` | Decides in-scope vs out-of-scope<br/>**before** calling any LLM | English / other-language queries<br/>(polite FR redirect) |
| Model<br/>`DeepSeek (NIM)` · `OpenRouter GPT-4o-mini` | Returns a grounded answer with<br/>citations `(source, page)` | "No good context" — silent on the LLM,<br/>logged as drift |

</div>

---

## 🚀 The MLOps process flow

The full system in one diagram — seven domains, three pipelines.

<div align="center">
  <img alt="StudyBot MLOps process flow" src="./docs/screenshots/00-mlops-flow.png" width="100%" />
</div>

> Designed for the soutenance presentation. Each card maps 1-to-1 to a
> file in this repo — see [Repository structure](#-repository-structure).

---

## 🖼️ Screenshots

<div align="center">

<table>
<tr>
<td width="50%" align="center">
<strong>Web UI · grounded answer with citations</strong><br/>
<img alt="StudyBot web UI" src="./docs/screenshots/01-ui.png" />
</td>
<td width="50%" align="center">
<strong>MLflow · ingestion + eval + classifier runs</strong><br/>
<img alt="MLflow UI" src="./docs/screenshots/02-mlflow.png" />
</td>
</tr>
<tr>
<td width="50%" align="center">
<strong>Prometheus · /metrics endpoint</strong><br/>
<img alt="Prometheus metrics" src="./docs/screenshots/03-metrics.png" />
</td>
<td width="50%" align="center">
<strong>Drift log · refused / out-of-scope requests</strong><br/>
<img alt="drift.jsonl" src="./docs/screenshots/04-logs.png" />
</td>
</tr>
</table>

</div>

---

## 🧭 What StudyBot is *not*

- **Not a general chatbot.** Refuses anything not in the indexed corpus.
- **Not multilingual** beyond FR / AR. English queries get a polite
  French redirect.
- **Not a tutor that invents examples** — every claim comes from a
  retrieved chunk, and the citation panel shows exactly which page.

---

## 🏗️ Architecture

```mermaid
flowchart TB
    classDef user fill:#0f172a,stroke:#475569,stroke-width:1px,color:#e2e8f0
    classDef api fill:#1e293b,stroke:#8b5cf6,stroke-width:2px,color:#f1f5f9
    classDef guard fill:#3b0764,stroke:#a855f7,stroke-width:2px,color:#fae8ff
    classDef store fill:#172554,stroke:#3b82f6,stroke-width:2px,color:#dbeafe
    classDef llm fill:#052e16,stroke:#22c55e,stroke-width:2px,color:#dcfce7
    classDef obs fill:#451a03,stroke:#f97316,stroke-width:2px,color:#ffedd5
    classDef offline fill:#0c4a6e,stroke:#0ea5e9,stroke-width:2px,color:#e0f2fe

    U[Browser / curl<br/>POST /ask]:::user
    F[FastAPI · /ask handler]:::api
    L{detect_language<br/>fr · ar · other}:::guard
    R[Retriever<br/>top-k from Chroma]:::store
    E[(Embedder<br/>MiniLM multilingue)]:::store
    C[(ChromaStore<br/>collection per<br/>level · branch)]:::store
    G{ScopeGuard<br/>similarity · classifier}:::guard
    M[LLM client<br/>DeepSeek · OpenAI]:::llm
    A[Answer + citations<br/>source · page]:::api
    O[/Prometheus + JSONL logs/]:::obs

    U --> F --> L
    L -- other --> A
    L -- fr · ar --> R --> E
    R --> C
    R --> G
    G -- in_scope=false --> A
    G -- in_scope=true --> M --> A
    F --> O

    subgraph offline ["⛏️ Offline pipelines (DVC + MLflow)"]
        direction LR
        I[data/pdfs/<level>/<branch>/<type>/*.pdf,docx]:::offline
        I --> P[pypdf · LibreOffice ·<br/>chunker · langdetect]:::offline
        P --> E2[(MiniLM<br/>embeddings)]:::offline
        E2 --> CHR[(Chroma index)]:::offline
        CHR --> EV[evaluate.py<br/>recall@k · MRR]:::offline
        EV --> ML[(MLflow<br/>3 experiments)]:::offline
    end

    CHR -. dvc repro .-> C
```

### Three decisions worth knowing

1. **Cosine similarity, not L2.** Chroma collections are created with
   `hnsw:space=cosine` so a similarity threshold in `[0, 1]` is meaningful.
2. **Citations come from retrieved chunks, never the LLM output.** The LLM
   is *instructed* to cite, but the API returns a `citations` array
   derived from each chunk's metadata. Hallucinated citation strings have
   nowhere to land.
3. **Scope guard is a strategy slot.** `SimilarityThresholdGuard` is the
   default. `ClassifierGuard` is fully wired and switchable via a single
   `SCOPE_GUARD=classifier` env flip — flip it, train the classifier
   (`scripts/train_scope_classifier.py`), restart.

---

## 🧰 Stack

<div align="center">

<a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white" /></a>
<a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" /></a>
<a href="https://docs.trychroma.com/"><img alt="ChromaDB" src="https://img.shields.io/badge/ChromaDB-FF6B35?style=flat-square&logo=databricks&logoColor=white" /></a>
<a href="https://www.sbert.net/"><img alt="sentence-transformers" src="https://img.shields.io/badge/sentence--transformers-FFD21E?style=flat-square&logo=huggingface&logoColor=black" /></a>
<a href="https://mlflow.org/"><img alt="MLflow" src="https://img.shields.io/badge/MLflow-0194E2?style=flat-square&logo=mlflow&logoColor=white" /></a>
<a href="https://dvc.org/"><img alt="DVC" src="https://img.shields.io/badge/DVC-13ADC7?style=flat-square&logo=dvc&logoColor=white" /></a>
<a href="https://scikit-learn.org/"><img alt="scikit-learn" src="https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&logo=scikitlearn&logoColor=white" /></a>
<a href="https://prometheus.io/"><img alt="Prometheus" src="https://img.shields.io/badge/Prometheus-E6522C?style=flat-square&logo=prometheus&logoColor=white" /></a>
<a href="https://www.docker.com/"><img alt="Docker" src="https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white" /></a>
<a href="https://github.com/features/actions"><img alt="GitHub Actions" src="https://img.shields.io/badge/Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white" /></a>
<a href="https://docs.astral.sh/ruff/"><img alt="Ruff" src="https://img.shields.io/badge/Ruff-D7FF64?style=flat-square&logo=ruff&logoColor=black" /></a>

</div>

LLM backends: **DeepSeek v4-flash** via NVIDIA NIM and any
**OpenAI-compatible** model via OpenRouter. Optional LibreOffice on the
host side for `.docx → .pdf` at ingest time. **CPU-only · no GPU · no
Colab.**

---

## 🚀 Quick start

<details open>
<summary><strong>Run with Docker (recommended)</strong></summary>

```bash
git clone https://github.com/killpathic/StudyBot.git
cd StudyBot
cp .env.example .env                # fill in DEEPSEEK_API_KEY and/or OPENAI_API_KEY
docker compose up                   # serves on :8000
curl http://localhost:8000/health
```

Open <http://localhost:8000> — pick level / branch / model, ask in
French or Arabic.

</details>

<details>
<summary><strong>Run from the prebuilt GHCR image</strong></summary>

```bash
docker run --rm -p 8000:8000 --env-file .env \
  ghcr.io/killpathic/studybot:latest
```

Image is published automatically on every `v*` tag — see
[release.yml](./.github/workflows/release.yml).

</details>

<details>
<summary><strong>Run without Docker</strong></summary>

```bash
./scripts/setup.sh                  # venv, deps, pre-commit hooks
cp .env.example .env
PYTHONPATH=src python -m uvicorn studybot.main:app \
  --host 127.0.0.1 --port 8000
```

</details>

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

### Activating the learned scope classifier

The repository ships a seeded label set
(`data/labels/scope_classifier.csv`, 50 rows balanced FR/AR · in/out of
scope) tied to the current corpus. The trained `model.pkl` is gitignored
— every contributor trains it locally so the artifact stays in sync
with the corpus they have.

```bash
PYTHONPATH=src python scripts/train_scope_classifier.py
# logs to MLflow experiment "studybot-scope-classifier"
# writes models/scope_classifier/{model.pkl, metadata.json}

# then flip the guard in your local .env
SCOPE_GUARD=classifier
```

`metadata.json` (committable) records the embedding model SHA, label-set
size, and holdout accuracy/F1 so the trained state is auditable even
though the binary blob isn't versioned in Git.

When the corpus changes, the labels need to be revised and the
classifier retrained — that's the **drift → relabel → retrain** loop
this project is designed to demonstrate.

---

## 📊 MLOps surfaces

<div align="center">

| Surface | URL / command |
| --- | --- |
| 🌐 Web UI | <http://localhost:8000/> |
| 📜 OpenAPI / Swagger | <http://localhost:8000/docs> |
| ❤️ Health | <http://localhost:8000/health> |
| 📈 **Prometheus metrics** | <http://localhost:8000/metrics> |
| 📝 **Structured request log** | `data/logs/requests.jsonl` |
| 🚨 **Drift log** (out-of-scope) | `data/logs/drift.jsonl` |
| 🧪 **MLflow UI** | `mlflow ui --backend-store-uri ./mlruns` → <http://localhost:5000> |
| 🧮 **Eval harness** | `python scripts/evaluate.py --k 5 --threshold 0.7` |
| 🔁 **Automated eval** | `dvc repro eval` (re-runs when index / eval-set / retrieval code change) |
| 📐 **Eval metrics** | `dvc metrics show` → `data/eval/metrics.json` (recall@1, recall@5, MRR) |
| 🪢 **DVC pipeline** | `dvc dag`, `dvc status`, `dvc repro` (chains ingest → eval) |
| 🧠 **Scope classifier** | `python scripts/train_scope_classifier.py` → `models/scope_classifier/metadata.json` |
| 🔔 **Retraining trigger** | [`docs/retraining.md`](./docs/retraining.md) |

</div>

---

## 🗺️ Roadmap

- **Phase 8 — Drop-and-forget ingestion** *(planned, spec only)*:
  watchdog daemon that auto-syncs `manifest.yaml` and triggers
  `dvc repro` when a PDF or DOCX lands in the corpus tree, with
  MLflow tagging and drift-aware classifier alerts. See
  [`docs/phase-8-auto-ingest.md`](./docs/phase-8-auto-ingest.md)
  for the full plan, PR sequence, and acceptance criteria.

---

## 📁 Repository structure

<details>
<summary><strong>Full repo layout</strong> — click to expand</summary>

```
StudyBot/
├── README.md                       this file
├── LICENSE                         GNU AGPL-3.0-or-later
├── LEGAL.md                        jurisdiction · commercial license · CLA pointer
├── CHANGELOG.md                    Keep-a-Changelog per-release record
├── CHECKLIST.md                    build phases + acceptance criteria
├── PROMPTS.md                      Claude Code prompts the maintainer uses
├── CONTRIBUTING.md                 PR process · signed commits · DVC docs
├── SECURITY.md                     vulnerability reporting policy
├── CODE_OF_CONDUCT.md              Contributor Covenant 2.1
│
├── Dockerfile                      multi-stage, python:3.11-slim, non-root user
├── docker-compose.yml              mounts ./data + ./mlruns; reads .env
├── pyproject.toml                  ruff + pytest + project metadata
├── requirements.txt                pinned == versions
│
├── .gitignore                      maintainer-private files, .env, DVC caches
├── .pre-commit-config.yaml         ruff + bandit + detect-secrets + EOF
├── .secrets.baseline               detect-secrets known-clean baseline
│
├── .github/
│   ├── CODEOWNERS                  * @killpathic
│   ├── CONTRIBUTORS_AGREEMENT.md   CLA v1.0
│   ├── dependabot.yml              monthly grouped CI/Docker; pip routine bumps off
│   ├── pull_request_template.md    PR checklist
│   ├── ISSUE_TEMPLATE/             bug · feature · task
│   └── workflows/
│       ├── ci.yml                  lint / test / security
│       ├── required-files.yml      forbids maintainer-private files in PRs
│       ├── cla.yml                 CLA Assistant — signature required to merge
│       └── release.yml             on `v*` tag → gate → GHCR → GitHub Release
│
├── .dvc/  .dvcignore  dvc.yaml  dvc.lock    DVC pipeline (ingest → eval)
│
├── docs/
│   ├── phase-8-auto-ingest.md      drop-and-forget ingestion spec
│   ├── retraining.md               recall@5<0.7 OR drift_rate>20%/week
│   └── screenshots/                README images + MLOps flow PNG
│
├── data/                           DVC-tracked, mostly gitignored
│   ├── pdfs/
│   │   ├── manifest.yaml           file ↔ (level, branch, type) — source of truth
│   │   ├── README.md               BYO-corpus guide
│   │   └── _sample/                two synthetic samples (FR/EN PDF + AR DOCX)
│   ├── eval/                       eval_set.csv + metrics.json
│   ├── labels/                     scope_classifier.csv (50 rows FR/AR)
│   └── logs/                       runtime-only — requests.jsonl + drift.jsonl
│
├── models/scope_classifier/        model.pkl (gitignored) + metadata.json (provenance)
│
├── scripts/
│   ├── setup.sh                    one-shot contributor bootstrap
│   ├── ingest.py · ingest_all.py   single-PDF + bulk ingestion CLIs
│   ├── generate_eval_set.py        bootstrap eval set from corpus chunks
│   ├── evaluate.py                 retrieval eval harness + MLflow run
│   ├── train_scope_classifier.py   Phase-7 trainer (refuses <50 rows)
│   └── _dev/build_sample_corpus.py dev-only — regenerates the synthetic samples
│
├── src/studybot/                   the package
│   ├── main.py                     FastAPI app, lifespan, /health, /metrics, GET /
│   ├── config.py                   pydantic-settings · SecretStr · validators
│   ├── ingestion/                  PDF/DOCX → chunks → vectors → Chroma
│   ├── retrieval/                  Retriever + cosine-similarity types
│   ├── routing/                    ScopeGuard strategies + i18n refusal messages
│   ├── llm/                        OpenAI-SDK-compatible adapters (DeepSeek + OpenAI)
│   ├── api/                        HTTP schemas + /ask handler
│   ├── monitoring/                 structured logs + Prometheus metrics
│   ├── mlops/                      MLflow tracking wrapper
│   └── web/static/                 single-page UI (Tailwind + RTL for Arabic)
│
└── tests/                          86 tests; LLM + Chroma + LibreOffice mocked
```

</details>

---

## 🤝 Contributing

Please read [`CONTRIBUTING.md`](./CONTRIBUTING.md) before opening a PR.
Short version:

1. Pick or open an issue.
2. Branch from `main`: `git checkout -b <type>/<short-name>`.
3. Code. Add tests for new logic.
4. Before pushing: `pre-commit run --all-files` and `pytest -q` must pass.
5. Open a PR against `main`. Fill in the template. CI must be green.
6. **Sign the CLA** (the bot will ask) — every external PR.
7. Wait for review from `@killpathic`.

You cannot push directly to `main`. This applies to the maintainer too —
all changes land via PR.

### Authority & moderation

- **`main`** is the only long-lived branch. PRs only.
- **Required CI checks**: `lint`, `test`, `security`,
  `forbid maintainer-private files`, `cla`.
- **CODEOWNERS**: `* @killpathic` (owner of record for technical merges).
- **Maintainers**:
  - **`@killpathic`** — owner and lead maintainer. Architecture,
    implementation, releases, and final say on merges.
  - **`@yassinefartassi`** — co-maintainer. Review and approval of
    pull requests during the early phases of the project.

---

## 📜 License

StudyBot is published under the
[**GNU Affero General Public License v3.0**](./LICENSE)
(`AGPL-3.0-or-later`).

If you run a modified version as a network service, AGPLv3 §13 requires
you to publish your full source code to every user of that service.

For:

- 🌍 **jurisdiction + venue** (Casablanca, Morocco),
- 💼 **commercial-licensing** opt-out for proprietary use,
- ✍️ the **Contributor License Agreement** every external PR must sign,
- 📚 the **corpus carve-out** (license covers code + `_sample/`, not your PDFs),
- ™️ **trademark** reservation on the name "StudyBot",

read [**`LEGAL.md`**](./LEGAL.md).

> **Note on v0.1.0.** Versions ≤ `v0.1.0` were published under
> `MIT OR Apache-2.0`. That license cannot be retroactively revoked —
> forks of those commits remain available under the original terms.
> All commits **after** the relicense are AGPLv3.

---

## 📓 Changelog

See [`CHANGELOG.md`](./CHANGELOG.md) for the per-release record. Latest
release: **v0.1.0** (2026-06-17).

<div align="center">

<sub>Built with 🌶️ in Morocco · MLOps school project · 2026</sub>

<br/>

<img alt="footer" src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12&height=100&section=footer" />

</div>
