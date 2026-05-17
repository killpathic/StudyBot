# StudyBot — RAG Study Assistant for Moroccan Lycée

A retrieval-augmented chatbot that answers student questions strictly from
uploaded PDF textbooks. Built as a school **MLOps** project.

## What it does

- Student picks **level** (Tronc Commun / 1ère Bac / 2ème Bac) and **branch**
  (Sciences Maths, PC, SVT, Lettres, Économie…).
- Student uploads or selects PDF course material.
- Student asks a question in **French or Arabic**.
- The system retrieves relevant passages and answers using one of two LLM
  backends — DeepSeek or OpenAI — selected per request.
- Answers are grounded in the PDFs only. Out-of-scope questions are refused.

## What it explicitly is NOT

- Not a general chatbot. Refuses anything not in the indexed corpus.
- Not multilingual beyond FR/AR. English queries return a polite refusal in FR.
- Not a tutor that invents examples — every claim must cite a chunk.

## MLOps positioning

This is **MLOps for a RAG system**, not classical model-training MLOps. The
"model" under management is the **retrieval+answering pipeline**, treated as a
versioned, evaluated, monitored artifact:

- **Versioning**: corpus, chunks, embeddings, and config versioned with DVC + git.
- **Experiment tracking**: MLflow logs every ingestion and eval run.
- **Evaluation**: labeled CSV of `(question, expected_source_page)` drives recall@k.
- **Monitoring**: structured JSON logs, Prometheus metrics, drift log.
- **Retraining trigger**: documented rule (recall@5 < 0.7 OR drift_rate > 20%/week).
- **Trained-model hook**: a learned scope classifier is fully scaffolded but
  dormant. Activation requires only labels + one command. See `CHECKLIST.md` Phase 7.

## Architecture

```
┌──────────────┐   ┌──────────────┐   ┌─────────────────┐
│  Web UI      │──▶│  FastAPI     │──▶│  Router         │
│              │   │  /ask /upload│   │  + Scope guard  │
└──────────────┘   └──────────────┘   └────────┬────────┘
                                               │
                            ┌──────────────────┴────┐
                            ▼                       ▼
                   ┌─────────────────┐    ┌──────────────────┐
                   │  Retriever      │    │  LLM adapter     │
                   │  ChromaDB       │    │  DeepSeek/OpenAI │
                   │  + multilingual │    │  (swappable)     │
                   │    embeddings   │    └──────────────────┘
                   └────────┬────────┘
                            ▼
                   ┌─────────────────┐
                   │  PDF ingestion  │
                   │  pypdf + chunk  │
                   └─────────────────┘
```

## Stack

Python 3.11 · FastAPI · ChromaDB · sentence-transformers
(`paraphrase-multilingual-MiniLM-L12-v2`) · pypdf · langdetect · MLflow · DVC ·
scikit-learn · Docker · pytest · ruff · bandit · GitHub Actions.

**CPU-only. No GPU. No Colab.**

## Quick start

```bash
# clone + setup (one command)
git clone https://github.com/<owner>/studybot.git
cd studybot
./scripts/setup.sh           # installs deps, pre-commit hooks, builds Docker

# run
cp .env.example .env         # fill in DEEPSEEK_API_KEY and/or OPENAI_API_KEY
docker compose up

# verify
curl http://localhost:8000/health
```

## Contributing

**Please read `CONTRIBUTING.md` before opening a PR.** Short version:

1. Pick or open an issue.
2. Create a branch: `git checkout -b feat/<short-name>`.
3. Code. Tests required for new logic.
4. Before pushing: `pre-commit run --all-files` and `pytest -q` must pass.
5. Open a PR against `main`. Fill in the template. CI must be green.
6. Wait for review from a maintainer (`@killpathic` or `@yassinefartassi`).

**You cannot push directly to `main`. All changes go through PRs.** This applies
to the maintainer too — it's a guarantee, not a courtesy.

## Repo structure (high level)

```
studybot/
├── README.md                  # this file (public)
├── CONTRIBUTING.md            # how to contribute (public)
├── CHECKLIST.md               # build phases + acceptance criteria (public)
├── PROMPTS.md                 # Claude Code prompts for the maintainer (public)
├── SECURITY.md                # security policy (public)
├── CODE_OF_CONDUCT.md         # behavior expectations (public)
├── CODEOWNERS                 # who reviews what (public)
├── .github/
│   ├── workflows/ci.yml
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── src/studybot/
├── tests/
├── scripts/
├── data/                      # gitignored, DVC-tracked
└── models/                    # mostly gitignored
```

## Authority & moderation

- **`main` is protected**. No direct pushes. PRs only. Required review.
- **Required CI checks**: ruff, bandit, pytest, secret scan.
- **CODEOWNERS** auto-requests review for sensitive paths (CI, security, configs).
- **Issue + PR templates** to keep discussions structured.
- **Maintainers**: `@killpathic` and `@yassinefartassi` (joint authority on architecture, merges, releases).

## License

Educational use. To be decided before any public release.
