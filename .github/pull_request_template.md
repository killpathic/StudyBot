# Pull Request

## Summary
<!-- 1-3 sentences. Why this change, not what. -->

## Linked CHECKLIST item / issue
<!-- e.g. "Phase 2 — PDF ingestion pipeline" or "Fixes #12" -->

## Changes
<!-- Bulleted list of the meaningful changes. Skip trivia. -->

-

## Checklist
- [ ] `pre-commit run --all-files` passes locally
- [ ] `pytest -q` passes locally
- [ ] `bandit -r src/ -ll` clean
- [ ] No secrets committed (detect-secrets clean)
- [ ] Tests added or updated for new logic
- [ ] Docs updated if behavior/API changed
- [ ] No edits to `PROGRESS.md` or `CLAUDE.md` (maintainer-private, gitignored)
- [ ] No third-party corpus content under `data/pdfs/` outside `_sample/` (real lesson PDFs/DOCX are gitignored on purpose)
- [ ] If a dependency was added: separate commit + why/size/license/last-release in description

## Breaking changes
<!-- Yes / No. If yes, describe migration. -->

## Notes for reviewer
<!-- Optional. Anything non-obvious or worth flagging. -->
