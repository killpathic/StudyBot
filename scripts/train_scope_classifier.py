#!/usr/bin/env python3
"""Train the dormant scope classifier.

Schema of data/labels/scope_classifier.csv:
    query,in_scope (0|1),level,branch,lang,note

Pipeline:
  1. Load CSV. Exit non-zero if fewer than --min-rows (default 50) labeled rows.
  2. Embed every query with the same sentence-transformers model used for
     retrieval (so the classifier shares the embedding space).
  3. Train a binary LogisticRegression on the embeddings.
  4. Persist:
       models/scope_classifier/model.pkl       (gitignored — binary blob)
       models/scope_classifier/metadata.json   (committable — provenance)
  5. Log an MLflow run under experiment "studybot-scope-classifier".

After training, set SCOPE_GUARD=classifier in .env to activate.

Usage:
    python scripts/train_scope_classifier.py
    python scripts/train_scope_classifier.py --csv path/x.csv --min-rows 30
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from studybot.config import get_settings  # noqa: E402

DEFAULT_CSV = ROOT / "data" / "labels" / "scope_classifier.csv"
MODEL_DIR = ROOT / "models" / "scope_classifier"
MODEL_PATH = MODEL_DIR / "model.pkl"
METADATA_PATH = MODEL_DIR / "metadata.json"


@dataclass(slots=True)
class LabelRow:
    query: str
    in_scope: int
    level: str
    branch: str
    lang: str
    note: str


def _load_rows(path: Path) -> list[LabelRow]:
    if not path.is_file():
        raise FileNotFoundError(f"labels CSV not found: {path}")
    with path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows: list[LabelRow] = []
        for raw in reader:
            try:
                rows.append(
                    LabelRow(
                        query=raw["query"],
                        in_scope=int(raw["in_scope"]),
                        level=raw["level"],
                        branch=raw["branch"],
                        lang=raw["lang"],
                        note=raw.get("note", ""),
                    )
                )
            except (KeyError, ValueError) as e:
                raise ValueError(f"bad CSV row {raw!r}: {e}") from e
    return rows


def _embedding_model_sha(name: str) -> str:
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:16]


def train(
    rows: list[LabelRow], embedding_model: str, *, random_state: int = 42
) -> tuple[object, dict[str, object]]:
    """Train a LogisticRegression on embedded queries. Returns (model, metrics)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import accuracy_score, f1_score
    from sklearn.model_selection import train_test_split

    from studybot.ingestion.embedder import Embedder

    embedder = Embedder(embedding_model)
    X = embedder.encode([r.query for r in rows])
    y = [r.in_scope for r in rows]

    classes = set(y)
    if len(classes) < 2:
        raise ValueError(
            f"need at least one in_scope=0 and one in_scope=1 row; got classes={classes}"
        )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=random_state, stratify=y
    )
    clf = LogisticRegression(max_iter=1000, random_state=random_state)
    clf.fit(X_train, y_train)
    y_pred = clf.predict(X_test)

    metrics: dict[str, object] = {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "f1": float(f1_score(y_test, y_pred, zero_division=0)),
        "n_train": int(len(y_train)),
        "n_test": int(len(y_test)),
    }
    return clf, metrics


def _save(model: object, metadata: dict[str, object]) -> None:
    import pickle

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    with MODEL_PATH.open("wb") as f:
        pickle.dump(model, f)
    METADATA_PATH.write_text(json.dumps(metadata, indent=2, default=str))


def _log_mlflow(
    tracking_uri: str, metadata: dict[str, object], metrics: dict[str, object]
) -> str | None:
    try:
        import mlflow

        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment("studybot-scope-classifier")
        with mlflow.start_run() as run:
            mlflow.log_params(
                {
                    "embedding_model": metadata["embedding_model"],
                    "embedding_model_sha": metadata["embedding_model_sha"],
                    "n_rows": metadata["n_rows"],
                    "random_state": metadata["random_state"],
                }
            )
            mlflow.log_metrics({k: float(v) for k, v in metrics.items()})
            mlflow.log_artifact(str(METADATA_PATH))
            return run.info.run_id
    except Exception:  # noqa: BLE001 — never let MLflow abort training
        logging.getLogger(__name__).exception("MLflow logging failed (training still saved)")
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument(
        "--min-rows",
        type=int,
        default=50,
        help="Minimum labeled rows required (default 50).",
    )
    parser.add_argument("--no-mlflow", action="store_true")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    rows = _load_rows(Path(args.csv))
    if len(rows) < args.min_rows:
        msg = (
            f"Need at least {args.min_rows} labeled rows to train. "
            f"Currently have {len(rows)}. See {args.csv}."
        )
        print(msg, file=sys.stderr)
        return 2

    settings = get_settings()
    model, metrics = train(rows, embedding_model=settings.embedding_model)

    metadata: dict[str, object] = {
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "n_rows": len(rows),
        "embedding_model": settings.embedding_model,
        "embedding_model_sha": _embedding_model_sha(settings.embedding_model),
        "random_state": 42,
        "metrics": metrics,
    }
    _save(model, metadata)

    run_id: str | None = None
    if not args.no_mlflow:
        run_id = _log_mlflow(settings.mlflow_tracking_uri, metadata, metrics)

    out = {**metadata, "mlflow_run_id": run_id, "model_path": str(MODEL_PATH)}
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
