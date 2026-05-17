"""Phase 3.5 — bulk ingest CLI driven by the manifest."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))


def _import_ingest_all():  # type: ignore[no-untyped-def]
    # Importing the script populates studybot on sys.path via its prologue.
    import importlib
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "ingest_all", REPO_ROOT / "scripts" / "ingest_all.py"
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_empty_manifest_exits_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text("pdfs: []\n")
    mod = _import_ingest_all()
    rc = mod.main(["--manifest", str(manifest), "--no-mlflow"])
    assert rc == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload == {"ingested": [], "skipped": [], "total": 0}


def test_manifest_missing_required_field(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text("pdfs:\n  - file: x.pdf\n    level: 2bac\n")  # branch missing
    mod = _import_ingest_all()
    with pytest.raises(ValueError, match="branch"):
        mod._load_manifest(manifest)


def test_manifest_not_found(tmp_path: Path) -> None:
    mod = _import_ingest_all()
    with pytest.raises(FileNotFoundError):
        mod._load_manifest(tmp_path / "nope.yaml")


def test_manifest_pdfs_must_be_list(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text("pdfs: not_a_list\n")
    mod = _import_ingest_all()
    with pytest.raises(ValueError, match="must be a list"):
        mod._load_manifest(manifest)


def test_manifest_type_defaults_to_lesson(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(
        "pdfs:\n  - file: 2bac/svt/lesson/x.pdf\n    level: 2bac\n    branch: svt\n"
    )
    mod = _import_ingest_all()
    entries = mod._load_manifest(manifest)
    assert entries[0]["type"] == "lesson"


def test_manifest_rejects_invalid_type(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(
        "pdfs:\n  - file: x.pdf\n    level: 2bac\n    branch: svt\n    type: bogus\n"
    )
    mod = _import_ingest_all()
    with pytest.raises(ValueError, match="invalid type"):
        mod._load_manifest(manifest)


def test_manifest_accepts_valid_types(tmp_path: Path) -> None:
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(
        "pdfs:\n"
        "  - {file: a.pdf, level: 2bac, branch: svt, type: lesson}\n"
        "  - {file: b.pdf, level: 2bac, branch: svt, type: exam}\n"
        "  - {file: c.pdf, level: 2bac, branch: svt, type: exercice}\n"
        "  - {file: d.pdf, level: 2bac, branch: svt, type: mixed}\n"
    )
    mod = _import_ingest_all()
    entries = mod._load_manifest(manifest)
    assert [e["type"] for e in entries] == ["lesson", "exam", "exercice", "mixed"]
