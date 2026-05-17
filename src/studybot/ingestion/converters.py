"""Document → PDF converter dispatch.

PDF files pass through unchanged. .docx files are converted via the
LibreOffice CLI (`libreoffice --headless --convert-to pdf`) and cached
under `.studybot-local/converted/<sha256-of-source-bytes>.pdf` so
re-ingestion of the same file doesn't re-shell-out.

The cache dir lives outside the corpus tree so DVC's `data/pdfs/` stage
deps stay clean.
"""

from __future__ import annotations

import hashlib
import logging
import os
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)


class ConversionError(RuntimeError):
    """Conversion failed or the converter isn't installed."""


class UnsupportedFormatError(ValueError):
    """File extension isn't one we know how to ingest."""


_DEFAULT_CACHE = Path(".studybot-local/converted")
_SUPPORTED_AS_IS = {".pdf"}
_NEEDS_CONVERSION = {".docx"}


def _file_sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(chunk)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def _which_libreoffice() -> str:
    for name in ("libreoffice", "soffice"):
        which = shutil.which(name)
        if which:
            return which
    raise ConversionError(
        "libreoffice (or soffice) binary not found on PATH. Install "
        "LibreOffice (`apt install libreoffice`) or pre-convert your "
        ".docx files to .pdf manually."
    )


def _convert_docx_to_pdf(src: Path, out_pdf: Path) -> None:
    """Spawn LibreOffice to convert src → out_pdf. Raises ConversionError on failure."""
    binary = _which_libreoffice()
    workdir = out_pdf.parent
    workdir.mkdir(parents=True, exist_ok=True)

    cmd = [
        binary,
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(workdir),
        str(src),
    ]
    logger.info("converting %s → %s via libreoffice", src.name, out_pdf.name)
    try:
        # 120 s is generous; a single docx → pdf is normally <5 s.
        subprocess.run(
            cmd,
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
            env={**os.environ, "HOME": os.environ.get("HOME", "/tmp")},  # nosec B108 — env relay only
        )
    except subprocess.TimeoutExpired as e:
        raise ConversionError(f"libreoffice timed out converting {src.name}") from e
    except subprocess.CalledProcessError as e:
        raise ConversionError(
            f"libreoffice failed for {src.name}: rc={e.returncode}\n"
            f"stdout: {e.stdout}\nstderr: {e.stderr}"
        ) from e

    # LibreOffice writes <stem>.pdf in --outdir; rename to our hashed cache name.
    produced = workdir / f"{src.stem}.pdf"
    if not produced.is_file():
        raise ConversionError(f"libreoffice did not produce {produced} for {src.name}")
    produced.rename(out_pdf)


def ensure_pdf(
    path: str | Path,
    *,
    cache_dir: str | Path | None = None,
) -> tuple[Path, str]:
    """Return (pdf_path_to_ingest, display_filename).

    For .pdf inputs both values are the same: the file passes through.

    For .docx inputs we convert via LibreOffice into
    `<cache_dir>/<sha256>.pdf` and return that, but the second tuple
    element is the ORIGINAL filename so citations / metadata still show
    the user-facing name (e.g. `arabe-lesson-1.docx`, page 3).
    """
    src = Path(path)
    if not src.is_file():
        raise FileNotFoundError(f"input not found: {src}")

    suffix = src.suffix.lower()
    if suffix in _SUPPORTED_AS_IS:
        return src, src.name
    if suffix not in _NEEDS_CONVERSION:
        raise UnsupportedFormatError(
            f"unsupported file extension {suffix!r}; expected one of "
            f"{sorted(_SUPPORTED_AS_IS | _NEEDS_CONVERSION)}"
        )

    cache = Path(cache_dir) if cache_dir is not None else _DEFAULT_CACHE
    digest = _file_sha256(src)
    cached_pdf = cache / f"{digest}.pdf"
    if cached_pdf.is_file():
        logger.debug("converter cache hit for %s → %s", src.name, cached_pdf.name)
        return cached_pdf, src.name

    _convert_docx_to_pdf(src, cached_pdf)
    return cached_pdf, src.name
