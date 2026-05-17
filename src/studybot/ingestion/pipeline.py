"""End-to-end ingestion orchestration: load → chunk → embed → upsert."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path

from studybot.config import Settings
from studybot.ingestion.chunker import chunk_documents
from studybot.ingestion.embedder import Embedder
from studybot.ingestion.loader import load_pdf
from studybot.ingestion.store import ChromaStore

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class IngestResult:
    source: str
    level: str
    branch: str
    pages_processed: int
    chunks_total: int
    chunks_new: int
    duration_seconds: float
    idempotent: bool  # True iff every chunk already existed in the store


def ingest_pdf(
    path: str | Path,
    *,
    level: str,
    branch: str,
    settings: Settings,
    embedder: Embedder | None = None,
    store: ChromaStore | None = None,
    doc_type: str = "lesson",
    source_name: str | None = None,
) -> IngestResult:
    """Run the full pipeline. Returns a structured result; raises on rejection.

    `embedder` and `store` are injectable so tests can supply doubles. Callers
    in production should leave them None and let the function build defaults.
    """
    t0 = time.perf_counter()

    embedder = embedder or Embedder(settings.embedding_model)
    store = store or ChromaStore(settings.chroma_dir)

    docs = load_pdf(
        path,
        max_mb=settings.max_pdf_mb,
        max_pages=settings.max_pdf_pages,
        source_name=source_name,
    )
    chunks = chunk_documents(
        docs,
        level=level,
        branch=branch,
        chunk_size=settings.chunk_size,
        overlap=settings.chunk_overlap,
        tokenizer=embedder,
        doc_type=doc_type,
    )

    if not chunks:
        return IngestResult(
            source=source_name or Path(path).name,
            level=level,
            branch=branch,
            pages_processed=len(docs),
            chunks_total=0,
            chunks_new=0,
            duration_seconds=time.perf_counter() - t0,
            idempotent=True,
        )

    existing = store.existing_ids(level, branch, [c.id for c in chunks])
    new_chunks = [c for c in chunks if c.id not in existing]
    if new_chunks:
        vectors = embedder.encode([c.text for c in new_chunks])
        for c, v in zip(new_chunks, vectors, strict=True):
            c.embedding = v
        store.upsert(level, branch, new_chunks)

    return IngestResult(
        source=source_name or Path(path).name,
        level=level,
        branch=branch,
        pages_processed=len(docs),
        chunks_total=len(chunks),
        chunks_new=len(new_chunks),
        duration_seconds=time.perf_counter() - t0,
        idempotent=len(new_chunks) == 0,
    )
