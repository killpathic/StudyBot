"""Query → top-k chunks. Embedder + Chroma do the work; this is the glue."""

from __future__ import annotations

from typing import Protocol

from studybot.retrieval.types import RetrievedChunk


class _Embedder(Protocol):
    def encode(self, texts: list[str]) -> list[list[float]]: ...


class _Store(Protocol):
    def query(
        self,
        level: str,
        branch: str,
        *,
        query_embeddings: list[list[float]],
        k: int,
    ) -> dict: ...


def _cosine_distance_to_similarity(distance: float) -> float:
    """Chroma cosine distance ∈ [0, 2]; similarity = 1 - distance ∈ [-1, 1].
    Clamp into [0, 1] so downstream thresholds stay intuitive.
    """
    sim = 1.0 - float(distance)
    if sim < 0.0:
        return 0.0
    if sim > 1.0:
        return 1.0
    return sim


class Retriever:
    """Stateless wrapper. Constructed once per request or process."""

    def __init__(self, store: _Store, embedder: _Embedder) -> None:
        self.store = store
        self.embedder = embedder

    def retrieve(
        self,
        query: str,
        *,
        level: str,
        branch: str,
        k: int = 5,
    ) -> list[RetrievedChunk]:
        query = (query or "").strip()
        if not query:
            return []

        vectors = self.embedder.encode([query])
        raw = self.store.query(level, branch, query_embeddings=vectors, k=k)

        ids = (raw.get("ids") or [[]])[0]
        docs = (raw.get("documents") or [[]])[0]
        metas = (raw.get("metadatas") or [[]])[0]
        dists = (raw.get("distances") or [[]])[0]

        out: list[RetrievedChunk] = []
        for i, doc, meta, dist in zip(ids, docs, metas, dists, strict=False):
            out.append(
                RetrievedChunk(
                    id=i,
                    text=doc or "",
                    score=_cosine_distance_to_similarity(dist),
                    metadata=dict(meta or {}),
                )
            )
        return out
