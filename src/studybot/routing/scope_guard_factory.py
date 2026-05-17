"""Strategy registry. Reads settings, returns the right ScopeGuard."""

from __future__ import annotations

from studybot.config import Settings
from studybot.routing.scope_guard_base import ScopeGuard
from studybot.routing.scope_guard_classifier import ClassifierGuard
from studybot.routing.scope_guard_similarity import SimilarityThresholdGuard


def make_scope_guard(settings: Settings) -> ScopeGuard:
    """Construct the configured scope guard.

    For `SCOPE_GUARD=classifier` we return a ClassifierGuard even when no
    trained model exists — that's per CHECKLIST acceptance: the app starts,
    and the first /ask call raises NotTrainedError → HTTP 503 with a clear
    message. Failing fast at startup would defeat the "dormant slot" design.
    """
    name = settings.scope_guard
    if name == "similarity":
        return SimilarityThresholdGuard(threshold=settings.scope_similarity_threshold)
    if name == "classifier":
        return ClassifierGuard()
    raise ValueError(f"unknown scope_guard: {name!r}")
