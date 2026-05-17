"""PDF → list[Document]. Hard rejection of malformed or oversized inputs."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from studybot.ingestion.document import Document


class IngestionError(ValueError):
    """Base class for all ingestion rejections."""


class NotAPdfError(IngestionError):
    pass


class PdfTooLargeError(IngestionError):
    pass


class PdfTooManyPagesError(IngestionError):
    pass


class EncryptedPdfError(IngestionError):
    pass


class CorruptPdfError(IngestionError):
    pass


def load_pdf(
    path: str | Path,
    *,
    max_mb: int = 50,
    max_pages: int = 500,
    source_name: str | None = None,
) -> list[Document]:
    """Read a PDF and return one Document per page.

    `source_name` overrides the value stored in `Document.source` — useful
    when the on-disk file is a cached conversion (e.g. `<sha256>.pdf`) but
    citations should display the original filename (e.g. `lesson.docx`).
    Defaults to `path.name`.

    Raises a subclass of IngestionError for every rejection case so callers
    can pattern-match without scraping messages.
    """
    p = Path(path)
    if p.suffix.lower() != ".pdf":
        raise NotAPdfError(f"not a .pdf file: {p.name}")
    if not p.is_file():
        raise NotAPdfError(f"file does not exist: {p}")
    display_name = source_name or p.name

    size_mb = p.stat().st_size / (1024 * 1024)
    if size_mb > max_mb:
        raise PdfTooLargeError(f"{p.name} is {size_mb:.1f} MB > {max_mb} MB limit")

    try:
        reader = PdfReader(str(p))
    except PdfReadError as e:
        raise CorruptPdfError(f"cannot parse {p.name}: {e}") from e

    if reader.is_encrypted:
        # Common case: downloaded PDFs carry the security flag with an empty
        # password. Try the empty password before giving up — only refuse if
        # the file is genuinely password-protected.
        try:
            decrypted = reader.decrypt("")
        except Exception:  # noqa: BLE001 — any decrypt error means we can't read it
            decrypted = 0
        if not decrypted:
            raise EncryptedPdfError(
                f"{p.name} is encrypted with a non-empty password; remove the password "
                "(e.g. `qpdf --decrypt --password=… in.pdf out.pdf`) and re-ingest."
            )

    n_pages = len(reader.pages)
    if n_pages > max_pages:
        raise PdfTooManyPagesError(f"{p.name} has {n_pages} pages > {max_pages} limit")

    docs: list[Document] = []
    for i, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as e:  # noqa: BLE001 — pypdf raises ad-hoc errors per page
            raise CorruptPdfError(f"cannot extract page {i} of {p.name}: {e}") from e
        docs.append(Document(text=text, page=i, source=display_name))
    return docs
