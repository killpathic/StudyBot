"""Phase 2 ingestion tests.

Embedder and ChromaStore are replaced with fakes so the suite is fast,
offline, and does not download the 500 MB sentence-transformers model.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import pytest
from pypdf import PdfWriter

from studybot.config import Settings
from studybot.ingestion.chunker import chunk_documents
from studybot.ingestion.document import Chunk, Document
from studybot.ingestion.loader import (
    CorruptPdfError,
    EncryptedPdfError,
    NotAPdfError,
    PdfTooLargeError,
    PdfTooManyPagesError,
    load_pdf,
)
from studybot.ingestion.pipeline import ingest_pdf
from studybot.ingestion.store import collection_name

# --- helpers -----------------------------------------------------------------


def _write_pdf(path: Path, pages: int = 1) -> Path:
    """Minimal valid PDF with `pages` blank pages.

    pypdf can't render text without a font setup, so we write empty pages and
    inject extractable text via metadata-free content streams isn't worth it.
    For text-extraction tests we monkeypatch PdfReader instead.
    """
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=72, height=72)
    with path.open("wb") as f:
        writer.write(f)
    return path


@dataclass
class FakeTokenizer:
    """Stand-in for the Embedder's tokenizer interface."""

    max_seq_length: int = 128

    def tokenize(self, text: str) -> list[int]:
        # one token per whitespace word — good enough for windowing tests
        return list(range(len(text.split())))

    def detokenize(self, ids: list[int]) -> str:
        return " ".join(f"w{i}" for i in ids)


class FakeEmbedder:
    """Returns deterministic length-3 vectors derived from the text hash."""

    max_seq_length = 128

    def tokenize(self, text: str) -> list[int]:
        return list(range(len(text.split())))

    def detokenize(self, ids: list[int]) -> str:
        return " ".join(f"w{i}" for i in ids)

    def encode(self, texts: list[str]) -> list[list[float]]:
        out: list[list[float]] = []
        for t in texts:
            h = hashlib.sha256(t.encode()).digest()
            out.append([h[0] / 255.0, h[1] / 255.0, h[2] / 255.0])
        return out


class FakeStore:
    """In-memory stand-in for ChromaStore."""

    def __init__(self) -> None:
        self.collections: dict[str, dict[str, Chunk]] = {}

    def _key(self, level: str, branch: str) -> str:
        return collection_name(level, branch)

    def existing_ids(self, level: str, branch: str, ids: list[str]) -> set[str]:
        col = self.collections.get(self._key(level, branch), {})
        return {i for i in ids if i in col}

    def upsert(self, level: str, branch: str, chunks: list[Chunk]) -> int:
        col = self.collections.setdefault(self._key(level, branch), {})
        for c in chunks:
            col[c.id] = c
        return len(chunks)

    def count(self, level: str, branch: str) -> int:
        return len(self.collections.get(self._key(level, branch), {}))


@pytest.fixture
def settings_for_ingest(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    monkeypatch.setenv("CHROMA_DIR", str(tmp_path / "chroma"))
    monkeypatch.setenv("PDF_DIR", str(tmp_path / "pdfs"))
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs"))
    monkeypatch.setenv("CHUNK_SIZE", "50")
    monkeypatch.setenv("CHUNK_OVERLAP", "10")
    monkeypatch.setenv("MAX_PDF_MB", "1")
    monkeypatch.setenv("MAX_PDF_PAGES", "5")
    return Settings()


# --- loader ------------------------------------------------------------------


def test_load_pdf_happy_path(tmp_path: Path) -> None:
    p = _write_pdf(tmp_path / "tiny.pdf", pages=3)
    docs = load_pdf(p)
    assert len(docs) == 3
    assert all(d.source == "tiny.pdf" for d in docs)
    assert [d.page for d in docs] == [1, 2, 3]


def test_load_pdf_rejects_non_pdf(tmp_path: Path) -> None:
    p = tmp_path / "not.txt"
    p.write_text("hello")
    with pytest.raises(NotAPdfError):
        load_pdf(p)


def test_load_pdf_rejects_oversized(tmp_path: Path) -> None:
    p = _write_pdf(tmp_path / "ok.pdf", pages=1)
    # Pretend max is 0 MB — anything is "too large".
    with pytest.raises(PdfTooLargeError):
        load_pdf(p, max_mb=0)


def test_load_pdf_rejects_too_many_pages(tmp_path: Path) -> None:
    p = _write_pdf(tmp_path / "big.pdf", pages=4)
    with pytest.raises(PdfTooManyPagesError):
        load_pdf(p, max_pages=3)


def test_load_pdf_rejects_encrypted(tmp_path: Path) -> None:
    p = tmp_path / "enc.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.encrypt(user_password="x", owner_password="y")  # pragma: allowlist secret
    with p.open("wb") as f:
        writer.write(f)
    with pytest.raises(EncryptedPdfError):
        load_pdf(p)


def test_load_pdf_accepts_empty_password_encryption(tmp_path: Path) -> None:
    """Downloaded PDFs often carry the security flag but no password.
    These should ingest, not get rejected."""
    p = tmp_path / "enc-empty.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.encrypt(user_password="", owner_password="owner")  # pragma: allowlist secret
    with p.open("wb") as f:
        writer.write(f)
    docs = load_pdf(p)
    assert len(docs) == 1
    assert docs[0].source == "enc-empty.pdf"


def test_load_pdf_rejects_corrupt(tmp_path: Path) -> None:
    p = tmp_path / "corrupt.pdf"
    p.write_bytes(b"%PDF-1.4\nthis is garbage, not a real pdf\n%%EOF")
    with pytest.raises(CorruptPdfError):
        load_pdf(p)


# --- chunker -----------------------------------------------------------------


def test_chunker_windows_with_overlap() -> None:
    text = " ".join(f"w{i}" for i in range(20))
    docs = [Document(text=text, page=1, source="x.pdf")]
    chunks = chunk_documents(
        docs,
        level="2bac",
        branch="svt",
        chunk_size=8,
        overlap=2,
        tokenizer=FakeTokenizer(),
    )
    assert len(chunks) >= 2
    assert all(c.metadata["level"] == "2bac" for c in chunks)
    assert all(c.metadata["branch"] == "svt" for c in chunks)
    assert all(c.metadata["page"] == 1 for c in chunks)
    # Default type when not provided
    assert all(c.metadata["type"] == "lesson" for c in chunks)
    # Deterministic ids
    ids = [c.id for c in chunks]
    assert len(ids) == len(set(ids))


def test_chunker_propagates_doc_type() -> None:
    text = " ".join(f"w{i}" for i in range(15))
    docs = [Document(text=text, page=1, source="x.pdf")]
    chunks = chunk_documents(
        docs,
        level="2bac",
        branch="svt",
        chunk_size=8,
        overlap=2,
        tokenizer=FakeTokenizer(),
        doc_type="exam",
    )
    assert chunks
    assert all(c.metadata["type"] == "exam" for c in chunks)


def test_chunker_skips_empty_pages() -> None:
    docs = [Document(text="", page=1, source="x.pdf"), Document(text="   ", page=2, source="x.pdf")]
    chunks = chunk_documents(
        docs, level="L", branch="B", chunk_size=8, overlap=2, tokenizer=FakeTokenizer()
    )
    assert chunks == []


# --- pipeline ----------------------------------------------------------------


def _patch_extracted_text(monkeypatch: pytest.MonkeyPatch, pages_text: list[str]) -> None:
    """Force PdfReader.pages[i].extract_text() to return pages_text[i]."""
    from pypdf import PageObject

    state = {"i": 0}

    def fake_extract(self, *a, **kw):  # type: ignore[no-untyped-def]
        i = state["i"]
        state["i"] = (i + 1) % max(1, len(pages_text))
        return pages_text[i] if i < len(pages_text) else ""

    monkeypatch.setattr(PageObject, "extract_text", fake_extract)


def test_pipeline_happy_and_idempotent(
    tmp_path: Path, settings_for_ingest: Settings, monkeypatch: pytest.MonkeyPatch
) -> None:
    p = _write_pdf(tmp_path / "doc.pdf", pages=2)
    _patch_extracted_text(monkeypatch, ["bonjour " * 30, "السلام " * 30])

    store = FakeStore()
    embedder = FakeEmbedder()

    r1 = ingest_pdf(
        p, level="2bac", branch="svt", settings=settings_for_ingest, embedder=embedder, store=store
    )
    assert r1.pages_processed == 2
    assert r1.chunks_total > 0
    assert r1.chunks_new == r1.chunks_total
    assert r1.idempotent is False
    assert store.count("2bac", "svt") == r1.chunks_new

    # Re-ingest the same file → all chunks hit existing_ids → 0 new.
    _patch_extracted_text(monkeypatch, ["bonjour " * 30, "السلام " * 30])
    r2 = ingest_pdf(
        p, level="2bac", branch="svt", settings=settings_for_ingest, embedder=embedder, store=store
    )
    assert r2.chunks_new == 0
    assert r2.idempotent is True
    assert store.count("2bac", "svt") == r1.chunks_new


def test_pipeline_rejects_non_pdf(tmp_path: Path, settings_for_ingest: Settings) -> None:
    p = tmp_path / "x.txt"
    p.write_text("hi")
    with pytest.raises(NotAPdfError):
        ingest_pdf(
            p,
            level="2bac",
            branch="svt",
            settings=settings_for_ingest,
            embedder=FakeEmbedder(),
            store=FakeStore(),
        )


# --- store -------------------------------------------------------------------


def test_collection_name_sanitizes() -> None:
    assert collection_name("2 Bac", "Sciences Maths") == "sb_2_bac_sciences_maths"
    assert collection_name("Tronc Commun", "PC") == "sb_tronc_commun_pc"
