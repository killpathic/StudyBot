"""Phase 3 retrieval tests. Embedder + Chroma replaced with fakes."""

from __future__ import annotations

import pytest

from studybot.retrieval.retriever import Retriever, _cosine_distance_to_similarity


class FakeEmbedder:
    def encode(self, texts: list[str]) -> list[list[float]]:
        return [[0.1, 0.2, 0.3] for _ in texts]


class FakeStore:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.last_call: dict | None = None

    def query(
        self,
        level: str,
        branch: str,
        *,
        query_embeddings: list[list[float]],
        k: int,
    ) -> dict:
        self.last_call = {
            "level": level,
            "branch": branch,
            "k": k,
            "n_embeddings": len(query_embeddings),
        }
        return self.payload


def test_distance_to_similarity_boundaries() -> None:
    assert _cosine_distance_to_similarity(0.0) == 1.0
    assert _cosine_distance_to_similarity(1.0) == pytest.approx(0.0)
    assert _cosine_distance_to_similarity(2.0) == 0.0
    # Out-of-range clamps:
    assert _cosine_distance_to_similarity(-0.5) == 1.0
    assert _cosine_distance_to_similarity(3.0) == 0.0


def test_retrieve_empty_query_short_circuits() -> None:
    r = Retriever(store=FakeStore({}), embedder=FakeEmbedder())
    assert r.retrieve("   ", level="2bac", branch="svt") == []


def test_retrieve_happy_path() -> None:
    payload = {
        "ids": [["a", "b", "c"]],
        "documents": [["doc-a", "doc-b", "doc-c"]],
        "metadatas": [[{"page": 1}, {"page": 2}, {"page": 3}]],
        "distances": [[0.1, 0.4, 1.5]],
    }
    store = FakeStore(payload)
    r = Retriever(store=store, embedder=FakeEmbedder())
    results = r.retrieve("où vit le tardigrade ?", level="2bac", branch="svt", k=3)
    assert [c.id for c in results] == ["a", "b", "c"]
    assert results[0].score == pytest.approx(0.9)
    assert results[1].score == pytest.approx(0.6)
    assert results[2].score == pytest.approx(0.0)  # clamped
    assert results[0].metadata == {"page": 1}
    assert store.last_call == {"level": "2bac", "branch": "svt", "k": 3, "n_embeddings": 1}
