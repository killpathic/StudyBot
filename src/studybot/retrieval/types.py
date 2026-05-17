"""Shared types for retrieval and scope routing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RetrievedChunk:
    """One nearest-neighbour result returned to the orchestrator.

    `score` is a cosine similarity in [0, 1] where 1 = identical.
    """

    id: str
    text: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)
