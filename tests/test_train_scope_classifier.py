"""Phase 7 — training script for the dormant scope classifier.

These tests mock the heavy bits (embedder + MLflow) so the script can be
exercised offline in <1 s. The real model file format and the count-gate
behavior are what we want to verify.
"""

from __future__ import annotations

import csv
import importlib.util
import json
import random
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _import_train():  # type: ignore[no-untyped-def]
    if "train_scope_classifier_script" in sys.modules:
        return sys.modules["train_scope_classifier_script"]
    spec = importlib.util.spec_from_file_location(
        "train_scope_classifier_script",
        REPO_ROOT / "scripts" / "train_scope_classifier.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _write_csv(path: Path, rows: list[tuple]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["query", "in_scope", "level", "branch", "lang", "note"])
        for r in rows:
            w.writerow(r)


def test_below_minimum_exits_with_documented_message(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_path = tmp_path / "labels.csv"
    _write_csv(
        csv_path,
        [
            ("q1", 1, "L", "B", "fr", ""),
            ("q2", 0, "L", "B", "fr", ""),
        ],
    )
    train = _import_train()
    rc = train.main(["--csv", str(csv_path), "--no-mlflow"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "50" in err or "Need at least" in err


def test_missing_csv_raises(tmp_path: Path) -> None:
    train = _import_train()
    with pytest.raises(FileNotFoundError):
        train._load_rows(tmp_path / "nope.csv")


def test_train_with_enough_rows_writes_artifacts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With ≥50 rows, training succeeds, writes model.pkl + metadata.json,
    and the function returns 0. Embedder mocked so this stays offline."""
    csv_path = tmp_path / "labels.csv"
    rng = random.Random(0)
    rows: list[tuple] = []
    for i in range(60):
        in_scope = i % 2
        rows.append(
            (
                f"question number {i} about whatever",
                in_scope,
                "tronc_commun",
                "anglais",
                "fr",
                "synthetic",
            )
        )
    rng.shuffle(rows)
    _write_csv(csv_path, rows)

    train = _import_train()

    # Redirect the script's MODEL_DIR / paths so we don't pollute the repo.
    monkeypatch.setattr(train, "MODEL_DIR", tmp_path / "models")
    monkeypatch.setattr(train, "MODEL_PATH", tmp_path / "models" / "model.pkl")
    monkeypatch.setattr(train, "METADATA_PATH", tmp_path / "models" / "metadata.json")

    # Mock Embedder so we don't download / load a real model.
    class _FakeEmbedder:
        def __init__(self, name: str) -> None:
            self.name = name

        def encode(self, texts: list[str]) -> list[list[float]]:
            # Deterministic but class-separable vectors so logistic regression converges.
            out: list[list[float]] = []
            for t in texts:
                # Hash a few features; not realistic but lets sklearn fit.
                h = hash(t) & 0xFFFF
                out.append([float(h & 0xFF) / 255.0, float((h >> 8) & 0xFF) / 255.0])
            return out

    monkeypatch.setattr("studybot.ingestion.embedder.Embedder", _FakeEmbedder)

    rc = train.main(["--csv", str(csv_path), "--no-mlflow"])
    assert rc == 0

    assert (tmp_path / "models" / "model.pkl").is_file()
    meta = json.loads((tmp_path / "models" / "metadata.json").read_text())
    assert meta["n_rows"] == 60
    assert "trained_at" in meta
    assert meta["embedding_model"]
    assert "metrics" in meta
    assert 0.0 <= meta["metrics"]["accuracy"] <= 1.0
