# `data/pdfs/` — bring your own corpus

The public repo ships **two tiny synthetic documents** under `_sample/` so
the demo works on a fresh clone with no real corpus:

- `_sample/tronc_commun/anglais/lesson/sample_to_be.pdf` — English lesson
  on the verb "to be".
- `_sample/1bac/arabe/lesson/sample_hal.docx` — Arabic lesson on الحال.

Both are original works (Walid G, 2026) and fall under the repo's
`MIT OR Apache-2.0` dual license.

Real lesson PDFs are **not** distributed: textbook material is
third-party copyrighted and not redistributable. To use StudyBot with a
real corpus, drop your own files under the convention path below and
re-run ingestion.

## Folder convention

```
data/pdfs/<level>/<branch>/<type>/<file>.{pdf,docx}
```

- `level` — one of `tronc_commun`, `1bac`, `2bac`.
- `branch` — `sm`, `pc`, `svt`, `lettres`, `economie`, or a language
  subject (`arabe`, `francais`, `anglais`).
- `type` — `lesson`, `exam`, `exercice`, or `mixed` (defaults to
  `lesson`).
- `.docx` files are auto-converted to PDF at ingest time via LibreOffice.
  Install LibreOffice if you plan to ship `.docx`.

## Manifest

`manifest.yaml` is the source of truth for ingestion. Every file you drop
under the convention path must also be listed there with its
`(level, branch, type)` tags.

After editing the manifest:

```bash
dvc repro ingest
```

This rebuilds the ChromaDB index. ChromaDB is **append-only by SHA-256
of chunks**, so re-runs are safe — you cannot lose previously indexed
content by re-running.

## Future: drop-and-forget ingestion

A watchdog-based daemon that watches this folder and triggers ingestion
automatically is specified as Phase 8 in
[`docs/phase-8-auto-ingest.md`](../../docs/phase-8-auto-ingest.md).
Until that ships, you edit `manifest.yaml` by hand.

## What is gitignored

Everything under `data/pdfs/` is gitignored **except**:

- `manifest.yaml`
- `README.md` (this file)
- `.gitkeep`
- the entire `_sample/` subtree

So you can drop real lesson files into your local checkout without ever
risking a commit that ships textbook content.
