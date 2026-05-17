"""Scope-guard protocol + value types.

`ScopeVerdict` is the public contract between the guard and the rest of the
system (router, /ask endpoint, drift logger). `NotTrainedError` lets the
dormant Phase-7 classifier signal "I am wired but have no model yet" without
crashing the app.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

from studybot.retrieval.types import RetrievedChunk


class NotTrainedError(RuntimeError):
    """Raised by ClassifierGuard when no trained model is available.

    Caught at the API layer and translated to an HTTP 503 with the actionable
    message in messages_fr / messages_ar.
    """


@dataclass(slots=True)
class ScopeVerdict:
    in_scope: bool
    reason: str  # short machine-readable tag: "in_scope" | "low_similarity" | …
    confidence: float  # ∈ [0, 1]; for the similarity guard, this is max(score)


@runtime_checkable
class ScopeGuard(Protocol):
    """Strategy interface for in-scope decisions."""

    def is_in_scope(
        self,
        query: str,
        top_chunks: list[RetrievedChunk],
    ) -> ScopeVerdict: ...
