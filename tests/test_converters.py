"""Phase 5.5 — docx → pdf converter dispatch.

LibreOffice is mocked out (we don't shell out from CI). We verify the
dispatch + cache + error behavior, not the conversion itself.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from studybot.ingestion.converters import (
    ConversionError,
    UnsupportedFormatError,
    ensure_pdf,
)


def test_pdf_passthrough(tmp_path: Path) -> None:
    p = tmp_path / "doc.pdf"
    p.write_bytes(b"%PDF-1.4 fake")
    out, name = ensure_pdf(p, cache_dir=tmp_path / "cache")
    assert out == p
    assert name == "doc.pdf"


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        ensure_pdf(tmp_path / "nope.pdf")


def test_unsupported_extension_raises(tmp_path: Path) -> None:
    p = tmp_path / "thing.txt"
    p.write_text("hi")
    with pytest.raises(UnsupportedFormatError):
        ensure_pdf(p, cache_dir=tmp_path / "cache")


def test_docx_converts_and_caches(tmp_path: Path) -> None:
    docx = tmp_path / "lesson.docx"
    docx.write_bytes(b"PK\x03\x04 fake docx bytes for hashing")
    cache = tmp_path / "cache"

    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):  # type: ignore[no-untyped-def]
        calls.append(list(cmd))
        # Simulate libreoffice's "<outdir>/<stem>.pdf" output.
        outdir = Path(cmd[cmd.index("--outdir") + 1])
        outdir.mkdir(parents=True, exist_ok=True)
        produced = outdir / f"{Path(cmd[-1]).stem}.pdf"
        produced.write_bytes(b"%PDF-1.4 converted")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    with (
        patch(
            "studybot.ingestion.converters._which_libreoffice", return_value="/usr/bin/libreoffice"
        ),
        patch("studybot.ingestion.converters.subprocess.run", side_effect=fake_run),
    ):
        out, name = ensure_pdf(docx, cache_dir=cache)

    assert out.is_file()
    assert out.suffix == ".pdf"
    assert out.parent == cache
    assert name == "lesson.docx"  # display name = original
    assert calls and "--convert-to" in calls[0] and "pdf" in calls[0]

    # Second call hits the cache → no subprocess invocation.
    with (
        patch(
            "studybot.ingestion.converters._which_libreoffice", return_value="/usr/bin/libreoffice"
        ),
        patch("studybot.ingestion.converters.subprocess.run") as run_mock,
    ):
        out2, _ = ensure_pdf(docx, cache_dir=cache)
        assert out2 == out
        run_mock.assert_not_called()


def test_docx_fails_when_libreoffice_missing(tmp_path: Path) -> None:
    docx = tmp_path / "lesson.docx"
    docx.write_bytes(b"PK")
    with patch("studybot.ingestion.converters.shutil.which", return_value=None):
        with pytest.raises(ConversionError, match="libreoffice"):
            ensure_pdf(docx, cache_dir=tmp_path / "cache")


def test_docx_fails_when_libreoffice_errors(tmp_path: Path) -> None:
    docx = tmp_path / "lesson.docx"
    docx.write_bytes(b"PK fake")

    def boom(cmd, **kwargs):  # type: ignore[no-untyped-def]
        raise subprocess.CalledProcessError(1, cmd, "stdout", "stderr boom")

    with (
        patch(
            "studybot.ingestion.converters._which_libreoffice", return_value="/usr/bin/libreoffice"
        ),
        patch("studybot.ingestion.converters.subprocess.run", side_effect=boom),
    ):
        with pytest.raises(ConversionError, match="libreoffice failed"):
            ensure_pdf(docx, cache_dir=tmp_path / "cache")
