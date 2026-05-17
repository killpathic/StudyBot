"""Thin MLflow wrapper for ingestion (and later eval) runs.

Uses MLflow's local-file backend at the tracking URI from config. No server
required — `mlflow ui` on the host points at `./mlruns/`.

This module is the **only** place we touch the mlflow API. Tests can mock
`log_ingest_run` end-to-end without importing mlflow.
"""

from __future__ import annotations

import hashlib
import logging
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from studybot.ingestion.pipeline import IngestResult

logger = logging.getLogger(__name__)

_EXPERIMENT_NAME = "studybot-ingestion"


def file_sha256(path: str | Path, *, chunk: int = 1 << 20) -> str:
    """Hex SHA-256 of a file's bytes. Streams 1 MiB at a time."""
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        while True:
            buf = f.read(chunk)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def _git_sha() -> str:
    """Short git SHA of HEAD, or 'unknown' if we're not in a repo."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
        return out.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


@contextmanager
def _mlflow_run(tracking_uri: str, run_name: str, tags: dict[str, str]) -> Iterator[object]:
    """Open an MLflow run with the local file backend. Yields the active run."""
    import mlflow

    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment(_EXPERIMENT_NAME)
    with mlflow.start_run(run_name=run_name, tags=tags) as run:
        yield run


def log_ingest_run(
    *,
    tracking_uri: str,
    pdf_path: str | Path,
    level: str,
    branch: str,
    chunk_size: int,
    chunk_overlap: int,
    embedding_model: str,
    result: IngestResult,
) -> str | None:
    """Log one ingestion run to MLflow. Returns run_id, or None on failure.

    Failures are caught and logged — never let an mlflow error abort an
    otherwise-successful ingestion.
    """
    try:
        pdf_hash = file_sha256(pdf_path)
        tags = {
            "git.sha": _git_sha(),
            "studybot.phase": "2.5",
            "studybot.kind": "ingestion",
            "studybot.level": level,
            "studybot.branch": branch,
        }
        run_name = f"ingest:{Path(pdf_path).name}:{level}:{branch}"

        with _mlflow_run(tracking_uri, run_name, tags) as run:
            import mlflow

            mlflow.log_params(
                {
                    "pdf_filename": Path(pdf_path).name,
                    "pdf_sha256": pdf_hash,
                    "level": level,
                    "branch": branch,
                    "chunk_size": chunk_size,
                    "chunk_overlap": chunk_overlap,
                    "embedding_model": embedding_model,
                }
            )
            mlflow.log_metrics(
                {
                    "pages_processed": float(result.pages_processed),
                    "chunks_total": float(result.chunks_total),
                    "chunks_new": float(result.chunks_new),
                    "duration_seconds": float(result.duration_seconds),
                    "idempotent": 1.0 if result.idempotent else 0.0,
                }
            )
            # Searchable attribute for "was this a no-op re-ingest?"
            mlflow.set_tag("studybot.idempotent", str(result.idempotent).lower())
            run_id = run.info.run_id  # type: ignore[attr-defined]

        logger.info("logged ingest run to mlflow: run_id=%s", run_id)
        return run_id
    except Exception:  # noqa: BLE001 — mlflow failures must not abort ingestion
        logger.exception("mlflow tracking failed; ingestion succeeded but was not logged")
        return None


def result_to_dict(result: IngestResult) -> dict[str, object]:
    """Best-effort serialization of an IngestResult for downstream tooling."""
    d = asdict(result)
    # Round floats for nicer logs.
    if "duration_seconds" in d:
        d["duration_seconds"] = round(float(d["duration_seconds"]), 4)
    return d


__all__ = ["file_sha256", "log_ingest_run", "result_to_dict"]
