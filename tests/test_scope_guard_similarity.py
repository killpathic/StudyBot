"""Phase 3 — SimilarityThresholdGuard tests."""

from __future__ import annotations

import pytest

from studybot.retrieval.types import RetrievedChunk
from studybot.routing.scope_guard_similarity import SimilarityThresholdGuard


def _chunks(*scores: float) -> list[RetrievedChunk]:
    return [
        RetrievedChunk(id=f"id{i}", text=f"t{i}", score=s, metadata={})
        for i, s in enumerate(scores)
    ]


def test_above_threshold_is_in_scope_fr_style() -> None:
    guard = SimilarityThresholdGuard(threshold=0.35)
    v = guard.is_in_scope("Quelle est la fonction de la mitochondrie ?", _chunks(0.78, 0.41))
    assert v.in_scope is True
    assert v.reason == "in_scope"
    assert v.confidence == pytest.approx(0.78)


def test_above_threshold_is_in_scope_ar_style() -> None:
    guard = SimilarityThresholdGuard(threshold=0.35)
    v = guard.is_in_scope("ما هي وظيفة الميتوكوندريا؟", _chunks(0.62, 0.40))
    assert v.in_scope is True
    assert v.reason == "in_scope"
    assert v.confidence == pytest.approx(0.62)


def test_off_topic_low_similarity() -> None:
    guard = SimilarityThresholdGuard(threshold=0.35)
    v = guard.is_in_scope("recette de tagine au poulet", _chunks(0.12, 0.08, 0.03))
    assert v.in_scope is False
    assert v.reason == "low_similarity"
    assert v.confidence == pytest.approx(0.12)


def test_empty_chunks_low_similarity() -> None:
    guard = SimilarityThresholdGuard(threshold=0.35)
    v = guard.is_in_scope("anything", [])
    assert v.in_scope is False
    assert v.reason == "low_similarity"
    assert v.confidence == 0.0


def test_threshold_is_not_hardcoded() -> None:
    chunks = _chunks(0.30)
    assert SimilarityThresholdGuard(threshold=0.25).is_in_scope("q", chunks).in_scope is True
    assert SimilarityThresholdGuard(threshold=0.40).is_in_scope("q", chunks).in_scope is False


def test_invalid_threshold_rejected() -> None:
    with pytest.raises(ValueError):
        SimilarityThresholdGuard(threshold=1.5)
    with pytest.raises(ValueError):
        SimilarityThresholdGuard(threshold=-0.1)
