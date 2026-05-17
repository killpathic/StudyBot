"""Similarity-threshold scope guard. Default and only active strategy in v1."""

from __future__ import annotations

from studybot.retrieval.types import RetrievedChunk
from studybot.routing.scope_guard_base import ScopeVerdict


class SimilarityThresholdGuard:
    """Verdict: in-scope iff `max(c.score) >= threshold`.

    The threshold is supplied at construction time so the strategy stays
    pure — the factory reads `settings.scope_similarity_threshold`.
    """

    def __init__(self, threshold: float) -> None:
        if not 0.0 <= threshold <= 1.0:
            raise ValueError(f"threshold must be in [0, 1], got {threshold}")
        self.threshold = float(threshold)

    def is_in_scope(
        self,
        query: str,  # noqa: ARG002 — query unused; included for protocol parity
        top_chunks: list[RetrievedChunk],
    ) -> ScopeVerdict:
        if not top_chunks:
            return ScopeVerdict(in_scope=False, reason="low_similarity", confidence=0.0)
        best = max(c.score for c in top_chunks)
        if best >= self.threshold:
            return ScopeVerdict(in_scope=True, reason="in_scope", confidence=best)
        return ScopeVerdict(in_scope=False, reason="low_similarity", confidence=best)
