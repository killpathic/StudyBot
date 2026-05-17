# Scope classifier — dormant slot

This directory holds the trained scope-classifier model. **By default it
is empty** — StudyBot ships with the similarity-threshold guard active.
The classifier is wired but dormant.

## When you would activate it

Switch to the classifier guard once the similarity threshold starts
producing systematic mistakes (visible in `data/logs/drift.jsonl`): legit
in-scope questions getting refused, or off-topic questions slipping
through. The classifier learns the boundary from examples and usually
beats a single global threshold once you have enough labels.

## 15-minute activation playbook

1. **Add labels.** Edit `data/labels/scope_classifier.csv`. Schema:

   ```csv
   query,in_scope,level,branch,lang,note
   "Explique le present perfect.",1,tronc_commun,anglais,fr,grammar in scope
   "Donne-moi une recette de tagine.",0,tronc_commun,anglais,fr,cooking out of scope
   ```

   - `in_scope`: `1` if the question SHOULD be answered from the
     indexed corpus for that (level, branch); `0` if it should be refused.
   - You need **at least 50 rows**, with both classes represented. Mix
     FR + AR. Mine your `data/logs/drift.jsonl` for real off-topic
     queries users sent.

2. **Train.** From the repo root:

   ```bash
   python scripts/train_scope_classifier.py
   ```

   This produces:
   - `models/scope_classifier/model.pkl` (gitignored — binary blob)
   - `models/scope_classifier/metadata.json` (committable — training
     date, row count, accuracy, F1, embedding-model id)

   It also logs an MLflow run under experiment
   `studybot-scope-classifier`.

3. **Flip the switch.** In `.env`:

   ```env
   SCOPE_GUARD=classifier
   ```

   Restart the app. The first `/ask` call lazy-loads `model.pkl`. If
   the file is missing the route returns **HTTP 503** with an
   actionable message — that's by design (fail loud, never silently
   degrade).

4. **Verify.**

   ```bash
   curl -s -X POST http://localhost:8000/ask \
     -H 'content-type: application/json' \
     -d '{"query":"recette de tagine","level":"tronc_commun","branch":"anglais","model":"deepseek"}'
   ```

   Expect `scope_verdict.in_scope=false` with `reason="classifier_low_proba"`.

## Roll-back

If the classifier behaves worse than the similarity guard, flip back:

```env
SCOPE_GUARD=similarity
```

Both implementations satisfy the same `ScopeGuard` Protocol — switching
is one env var, no code change.

## Files

| File | Tracked by git? | What it is |
|---|---|---|
| `README.md` (this file) | ✅ | activation guide |
| `model.pkl` | ❌ (gitignored) | the trained LogisticRegression |
| `metadata.json` | ✅ | provenance / metrics; safe to commit |
