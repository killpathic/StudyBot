"""Plain-data containers used across the ingestion pipeline.

Kept dependency-free so tests can build them without ChromaDB or
sentence-transformers installed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Document:
    """One page of source text plus where it came from."""

    text: str
    page: int  # 1-indexed
    source: str  # filename (basename), not full path


@dataclass(slots=True)
class Chunk:
    """A retrievable unit: text + metadata + optional precomputed embedding."""

    id: str  # deterministic SHA-256-derived id (drives idempotency)
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)
    embedding: list[float] | None = None
