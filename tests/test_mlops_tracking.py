"""Phase 2.5 — MLflow ingestion tracking.

We hit the real mlflow library with the local file backend in a tmp dir, so
the tests both prove our wrapper works and exercise mlflow's actual storage.
The whole thing runs offline.
"""

from __future__ import annotations

from pathlib import Path

import mlflow
import pytest

from studybot.ingestion.pipeline import IngestResult
from studybot.mlops.tracking import _EXPERIMENT_NAME, file_sha256, log_ingest_run


def _fake_result(idempotent: bool = False) -> IngestResult:
    return IngestResult(
        source="doc.pdf",
        level="2bac",
        branch="svt",
        pages_processed=10,
        chunks_total=42,
        chunks_new=0 if idempotent else 42,
        duration_seconds=1.234,
        idempotent=idempotent,
    )


def test_file_sha256_is_stable(tmp_path: Path) -> None:
    import hashlib

    payload = b"hello world\n"
    p = tmp_path / "x.bin"
    p.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()
    assert file_sha256(p) == expected
    # second call is identical
    assert file_sha256(p) == file_sha256(p)


def test_log_ingest_run_persists_params_and_metrics(tmp_path: Path) -> None:
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake bytes for hashing only")
    tracking_uri = str(tmp_path / "mlruns")

    run_id = log_ingest_run(
        tracking_uri=tracking_uri,
        pdf_path=pdf,
        level="2bac",
        branch="svt",
        chunk_size=500,
        chunk_overlap=50,
        embedding_model="sentence-transformers/test",
        result=_fake_result(),
    )
    assert run_id is not None

    # Read it back via mlflow's client API against the same backend.
    mlflow.set_tracking_uri(tracking_uri)
    exp = mlflow.get_experiment_by_name(_EXPERIMENT_NAME)
    assert exp is not None
    runs = mlflow.search_runs(experiment_ids=[exp.experiment_id], output_format="list")
    assert len(runs) == 1
    run = runs[0]

    assert run.data.params["pdf_filename"] == "doc.pdf"
    assert run.data.params["level"] == "2bac"
    assert run.data.params["branch"] == "svt"
    assert run.data.params["chunk_size"] == "500"
    assert run.data.params["chunk_overlap"] == "50"
    assert run.data.params["embedding_model"] == "sentence-transformers/test"
    assert run.data.params["pdf_sha256"] == file_sha256(pdf)

    assert run.data.metrics["pages_processed"] == 10.0
    assert run.data.metrics["chunks_total"] == 42.0
    assert run.data.metrics["chunks_new"] == 42.0
    assert run.data.metrics["idempotent"] == 0.0

    assert run.data.tags["studybot.kind"] == "ingestion"
    assert run.data.tags["studybot.idempotent"] == "false"
    assert "git.sha" in run.data.tags


def test_log_ingest_run_idempotent_flag(tmp_path: Path) -> None:
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    tracking_uri = str(tmp_path / "mlruns")

    run_id = log_ingest_run(
        tracking_uri=tracking_uri,
        pdf_path=pdf,
        level="2bac",
        branch="svt",
        chunk_size=500,
        chunk_overlap=50,
        embedding_model="sentence-transformers/test",
        result=_fake_result(idempotent=True),
    )
    assert run_id is not None

    mlflow.set_tracking_uri(tracking_uri)
    exp = mlflow.get_experiment_by_name(_EXPERIMENT_NAME)
    runs = mlflow.search_runs(experiment_ids=[exp.experiment_id], output_format="list")
    assert runs[0].data.tags["studybot.idempotent"] == "true"
    assert runs[0].data.metrics["idempotent"] == 1.0


def test_log_ingest_run_swallows_mlflow_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """If mlflow blows up, ingestion still succeeds — we just return None."""
    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF")

    def boom(*_a, **_kw):  # type: ignore[no-untyped-def]
        raise RuntimeError("mlflow is unhappy")

    monkeypatch.setattr(mlflow, "start_run", boom)
    run_id = log_ingest_run(
        tracking_uri=str(tmp_path / "mlruns"),
        pdf_path=pdf,
        level="2bac",
        branch="svt",
        chunk_size=500,
        chunk_overlap=50,
        embedding_model="x",
        result=_fake_result(),
    )
    assert run_id is None
