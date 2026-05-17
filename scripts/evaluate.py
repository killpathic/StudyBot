#!/usr/bin/env python3
"""Retrieval-only eval harness.

Reads data/eval/eval_set.csv, runs the live Retriever for each row, and
computes:
  - recall@1
  - recall@5  (or whichever K you specify)
  - MRR

A retrieved chunk counts as a hit if its (source, page) matches the
expected_source / expected_page columns. MLflow run includes per-row
hit/miss as metrics so you can diff regressions.

Usage:
    python scripts/evaluate.py
    python scripts/evaluate.py --eval-set path/to/file.csv --k 5 --no-mlflow
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from studybot.config import get_settings  # noqa: E402
from studybot.ingestion.embedder import Embedder  # noqa: E402
from studybot.ingestion.store import ChromaStore  # noqa: E402
from studybot.retrieval.retriever import Retriever  # noqa: E402


@dataclass(slots=True)
class EvalRow:
    question: str
    level: str
    branch: str
    expected_source: str
    expected_page: str  # kept as str for tolerance — Chroma metadata is mixed types

    @classmethod
    def from_csv(cls, raw: dict[str, str]) -> EvalRow:
        return cls(
            question=raw["question"],
            level=raw["level"],
            branch=raw["branch"],
            expected_source=raw["expected_source"],
            expected_page=str(raw["expected_page"]),
        )


@dataclass(slots=True)
class EvalResult:
    rows: int
    recall_at_1: float
    recall_at_k: float
    mrr: float
    k: int
    duration_seconds: float


def _is_hit(meta: dict, expected_source: str, expected_page: str) -> bool:
    src = str(meta.get("source", ""))
    page = str(meta.get("page", ""))
    return src == expected_source and page == expected_page


def evaluate(rows: list[EvalRow], retriever: Retriever, k: int) -> EvalResult:
    t0 = time.perf_counter()
    hits_at_1 = 0
    hits_at_k = 0
    mrr_sum = 0.0
    for row in rows:
        results = retriever.retrieve(row.question, level=row.level, branch=row.branch, k=k)
        rank = None
        for i, c in enumerate(results, start=1):
            if _is_hit(c.metadata, row.expected_source, row.expected_page):
                rank = i
                break
        if rank == 1:
            hits_at_1 += 1
        if rank is not None and rank <= k:
            hits_at_k += 1
            mrr_sum += 1.0 / rank
    n = len(rows) or 1
    return EvalResult(
        rows=len(rows),
        recall_at_1=hits_at_1 / n,
        recall_at_k=hits_at_k / n,
        mrr=mrr_sum / n,
        k=k,
        duration_seconds=time.perf_counter() - t0,
    )


def _load_rows(path: Path) -> list[EvalRow]:
    if not path.is_file():
        raise FileNotFoundError(f"eval set not found: {path}")
    with path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return [EvalRow.from_csv(row) for row in reader]


def _log_to_mlflow(tracking_uri: str, result: EvalResult, eval_set: str) -> str | None:
    try:
        import mlflow

        mlflow.set_tracking_uri(tracking_uri)
        mlflow.set_experiment("studybot-eval")
        with mlflow.start_run() as run:
            mlflow.log_params({"eval_set": eval_set, "k": result.k, "n_rows": result.rows})
            mlflow.log_metrics(
                {
                    "recall_at_1": result.recall_at_1,
                    "recall_at_k": result.recall_at_k,
                    "mrr": result.mrr,
                    "duration_seconds": result.duration_seconds,
                }
            )
            return run.info.run_id
    except Exception:  # noqa: BLE001
        logging.getLogger(__name__).exception("MLflow logging failed (eval still ran)")
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eval-set", default=str(ROOT / "data" / "eval" / "eval_set.csv"))
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--no-mlflow", action="store_true")
    parser.add_argument(
        "--threshold", type=float, default=None, help="Exit non-zero if recall@k falls below this."
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    settings = get_settings()
    rows = _load_rows(Path(args.eval_set))
    embedder = Embedder(settings.embedding_model)
    store = ChromaStore(settings.chroma_dir)
    retriever = Retriever(store=store, embedder=embedder)

    result = evaluate(rows, retriever, k=args.k)
    run_id = None
    if not args.no_mlflow:
        run_id = _log_to_mlflow(settings.mlflow_tracking_uri, result, args.eval_set)

    payload = {
        "n_rows": result.rows,
        "k": result.k,
        "recall@1": round(result.recall_at_1, 4),
        f"recall@{result.k}": round(result.recall_at_k, 4),
        "mrr": round(result.mrr, 4),
        "duration_seconds": round(result.duration_seconds, 3),
        "mlflow_run_id": run_id,
    }
    print(json.dumps(payload, indent=2))

    if args.threshold is not None and result.recall_at_k < args.threshold:
        print(
            f"FAIL: recall@{result.k} ({result.recall_at_k:.3f}) "
            f"< threshold ({args.threshold:.3f})",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
