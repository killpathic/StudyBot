# Retraining trigger

StudyBot's "model" is the retrieval+answering pipeline, not a trained
network. "Retraining" means re-chunking and re-embedding the corpus
under a different configuration (chunk size, overlap, embedder, scope
threshold).

## Trigger rule

Re-run the ingestion pipeline when **either** condition holds:

1. `recall@5 < 0.7` on the curated eval set (run `scripts/evaluate.py`).
2. `drift_rate > 20% per week` — the fraction of `/ask` calls that
   returned `scope_verdict.in_scope == false` exceeds 20% of total
   requests over a rolling 7-day window. Counted from
   `data/logs/drift.jsonl` divided by total requests in
   `data/logs/requests.jsonl`.

When triggered, the standard playbook is:

```bash
# 1. Inspect: what does the eval failure or drift look like?
python scripts/evaluate.py --k 5

# 2. Decide. Usually one of:
#    (a) chunk size too big (truncation visible during embedding) → halve it
#    (b) embedder doesn't match the language mix → swap model
#    (c) scope threshold too strict / loose → adjust SCOPE_SIMILARITY_THRESHOLD

# 3. Re-ingest with the new config.
dvc repro ingest

# 4. Re-run eval — confirm the regression resolved.
python scripts/evaluate.py --k 5 --threshold 0.7

# 5. Commit the dvc.lock + any config change; push DVC artifacts.
dvc push
git add dvc.lock src/studybot/config.py
git commit -m "chore(corpus): re-ingest with new chunk config"
```

## Operational notes

- The eval set is in `data/eval/eval_set.csv`. Initial 20 rows were
  auto-generated from corpus chunks — they're a baseline, not ground
  truth. Replace with hand-curated questions as you accumulate them.
- `scripts/evaluate.py --threshold 0.7` exits non-zero on regression,
  so it's safe to wire into local pre-PR checks.
- CI does not currently run the eval gate (the Chroma index isn't in
  CI). The eval gate is enforced locally. Adding it to CI requires a
  cloud DVC remote — see the `dvc-storage` note in `CONTRIBUTING.md`.
- Drift rate is computed from log files today; a future phase may
  surface it as a Prometheus gauge with a windowed counter.

## What is NOT a retraining trigger

- One-off bad answer from the LLM (the LLM is a black box; we don't
  re-ingest because of LLM quirks — file a bug with the prompt and the
  bad output).
- A spike in refusals for a single new topic — that's a corpus gap, not
  a regression. Add the relevant PDF and re-ingest, but keep the chunk
  config.
