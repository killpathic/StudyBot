# Contributing to StudyBot

Thanks for helping. This is a school MLOps project — small, opinionated, and
strict about quality. Read this before opening a PR.

## Maintainers

- **`@killpathic`** — owner and lead maintainer. Architecture,
  implementation, releases, and the CODEOWNER of record on every path.
  Final say on merges.
- **`@yassinefartassi`** — co-maintainer. Review and approval of
  pull requests during the early phases of the project.

## TL;DR

1. Pick an open issue (or open one).
2. Branch from `main`: `<type>/<short-name>` (e.g. `feat/ingestion-loader`).
3. Code. Add tests for new logic.
4. Run `pre-commit run --all-files` and `pytest -q` — both must pass.
5. Open a PR against `main`. Fill in the template. CI must be green.
6. A maintainer reviews and merges.

You cannot push directly to `main`. This applies to the maintainers too — all
changes land via PR.

## Setup

```bash
git clone https://github.com/killpathic/StudyBot.git
cd StudyBot
./scripts/setup.sh        # venv, deps, pre-commit hooks, docker build
cp .env.example .env      # fill in DEEPSEEK_API_KEY and/or OPENAI_API_KEY
```

The setup script defaults to `python3.11`. Override with
`PYTHON=/path/to/python3.11 ./scripts/setup.sh` if your interpreter lives
elsewhere.

## Branching model

- `main` is protected. PRs only. 1 approval required. CI must be green.
- Feature branches: `<type>/<short-description>`.
- Allowed types: `feat`, `fix`, `chore`, `refactor`, `docs`, `test`, `ci`,
  `perf`, `build`.
- Keep branches short-lived. Rebase on `main` before requesting review.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/) only.

```
<type>(<scope>): <subject>

<body — why, not what>
```

- Subject under 72 chars, imperative mood, no trailing period.
- One logical change per commit. Squash on merge.
- Reference an issue (`Fixes #12`) or a CHECKLIST phase when relevant.

## Before opening a PR

```bash
pre-commit run --all-files
pytest -q
```

Both must pass locally. CI runs the same checks plus `bandit` and secret
scanning.

## Adding a dependency

Add to `requirements.txt` (pinned with `==`) **in a separate commit** and
include in the PR description:

- **Why**: what does this unlock?
- **Size**: install size on disk.
- **License**: MIT / Apache-2.0 / etc.
- **Last release**: most recent upstream release date.

This keeps dependency review cheap and reversible.

## Running the app

```bash
docker compose up         # serves on :8000
curl http://localhost:8000/health
```

## Data + DVC

The corpus (PDFs under `data/pdfs/`) and the ChromaDB index
(`data/chroma/`) are tracked by **DVC**, not by git. The local DVC remote
lives at `./dvc-storage/` (gitignored).

**Layout.** Documents are organized in subfolders by level, branch, and type:

```
data/pdfs/
  <level>/<branch>/<type>/<file>.{pdf,docx}
```

The path is a convention for navigation; the manifest is the truth.

**Accepted formats:** `.pdf` (passthrough) and `.docx` (auto-converted
to PDF via LibreOffice at ingest time; the converted PDF is cached
under `.studybot-local/converted/<sha256>.pdf` so re-ingest is cheap).
Citations still display the original filename
(`[source: lesson.docx, page 3]`). Installing LibreOffice is required
only if you have `.docx` files in the corpus:

```bash
sudo apt install libreoffice
```

**Manifest.** Every PDF must be listed in `data/pdfs/manifest.yaml` with
its tags:

```yaml
pdfs:
  - file: 2bac/svt/lesson/svt-2bac-genetique.pdf
    level: 2bac
    branch: svt
    type: lesson
  - file: 2bac/svt/exam/svt-2bac-national-2024.pdf
    level: 2bac
    branch: svt
    type: exam
  - file: 1bac/pc/exercice/pc-1bac-tp-electricite.pdf
    level: 1bac
    branch: pc
    type: exercice
```

Allowed values:

- `level`: `tronc_commun | 1bac | 2bac`
- `branch`: `sm | pc | svt | lettres | economie` (specialization tracks) or
  `arabe | francais | anglais` (language subjects)
- `type`:  `lesson | exam | exercice | mixed` (default: `lesson`)

`type` is stored as chunk metadata only — it does **not** split the
Chroma collection. One collection per `(level, branch)`. The `type` tag
is there so eval slices and future UI filters can ask "answer using only
exam-style material" without re-indexing.

**Rebuild the index from scratch:**

```bash
dvc repro ingest          # runs scripts/ingest_all.py end-to-end
```

**Push / pull the corpus + index to the local remote:**

```bash
dvc push                  # publishes data/pdfs/ and data/chroma/ to ./dvc-storage
dvc pull                  # the inverse, on a fresh clone
```

**Pre-PR checks.** Run `dvc status` to confirm `data/chroma/` matches the
declared outputs of the `ingest` stage. PRs that change ingestion code
(`src/studybot/ingestion/`, `scripts/ingest_all.py`, or the chunker
config) should be accompanied by a `dvc repro` so the lockfile stays in
sync.

## Tests

- `pytest -q` runs the full suite.
- New logic needs a test. New endpoints need an integration test.
- Out-of-scope refusal is a core feature — test it.

## What goes in a PR

- A focused change. If you find yourself describing two things, split the PR.
- Updated tests.
- Updated docs if behavior or API changed.
- A linked CHECKLIST item (most work maps to a phase).
- No changes to `PROGRESS.md` or `CLAUDE.md` — those are maintainer-private
  and gitignored. CI rejects PRs that touch them.

## Reviewer rules

- The maintainer (`@killpathic`) approves and merges PRs.
- CODEOWNERS auto-requests review on every path.
- Reviewer asks: does this match the CHECKLIST item? Are tests honest?
  Any secrets leaked? Any new deps justified?

## Signed commits

`main` is protected and may require **signed commits**. Set this up once:

```bash
# Option A — GPG
gpg --full-generate-key                       # 4096-bit RSA, your GitHub email
gpg --list-secret-keys --keyid-format=long    # copy the key id
git config --global user.signingkey <KEYID>
git config --global commit.gpgsign true

# Option B — SSH (recommended if you already use SSH for git)
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
```

Then upload the public key to GitHub under **Settings → SSH and GPG keys**
(matching the type). Enable **Vigilant mode** under
**Settings → Code, planning, and automation → Vigilant mode** so all your
commits show as Verified on github.com. See the
[GitHub signed-commit docs](https://docs.github.com/en/authentication/managing-commit-signature-verification)
for the full reference.

## Security

See `SECURITY.md`. Report vulnerabilities privately via the repo's
**Security → Report a vulnerability** form (GitHub Security Advisories).

## Code of conduct

See `CODE_OF_CONDUCT.md`. Be kind. We're learning.
