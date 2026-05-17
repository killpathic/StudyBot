"""ChromaDB persistent store. One collection per (level, branch)."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from studybot.ingestion.document import Chunk

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)

_SAFE = re.compile(r"[^a-z0-9]+")


def collection_name(level: str, branch: str) -> str:
    return f"sb_{_SAFE.sub('_', level.lower())}_{_SAFE.sub('_', branch.lower())}".strip("_")


class _Collection(Protocol):
    def upsert(
        self,
        *,
        ids: list[str],
        documents: list[str],
        embeddings: list[list[float]],
        metadatas: list[dict],
    ) -> None: ...
    def get(self, *, ids: list[str]) -> dict: ...
    def count(self) -> int: ...


class ChromaStore:
    """Wrapper around chromadb.PersistentClient.

    The chroma client is imported lazily so tests that only need
    `collection_name` don't pay the import cost.
    """

    def __init__(self, persist_dir: str | Path):
        self.persist_dir = str(persist_dir)
        Path(self.persist_dir).mkdir(parents=True, exist_ok=True)
        self._client = None

    def _get_client(self):  # type: ignore[no-untyped-def]
        if self._client is None:
            import chromadb

            self._client = chromadb.PersistentClient(path=self.persist_dir)
        return self._client

    def collection(self, level: str, branch: str) -> _Collection:
        name = collection_name(level, branch)
        # cosine distance ∈ [0, 2]; similarity = 1 - distance is well-defined.
        return self._get_client().get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    def existing_ids(self, level: str, branch: str, ids: list[str]) -> set[str]:
        if not ids:
            return set()
        col = self.collection(level, branch)
        got = col.get(ids=ids)
        return set(got.get("ids") or [])

    def upsert(self, level: str, branch: str, chunks: list[Chunk]) -> int:
        if not chunks:
            return 0
        col = self.collection(level, branch)
        col.upsert(
            ids=[c.id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=[c.embedding or [] for c in chunks],
            metadatas=[c.metadata for c in chunks],
        )
        return len(chunks)

    def count(self, level: str, branch: str) -> int:
        return self.collection(level, branch).count()

    def query(
        self,
        level: str,
        branch: str,
        *,
        query_embeddings: list[list[float]],
        k: int,
    ) -> dict:
        """Run a nearest-neighbour query. Returns chroma's raw dict.

        The raw shape is:
            {ids: [[...]], documents: [[...]], metadatas: [[...]], distances: [[...]]}
        with one inner list per query embedding.
        """
        col = self.collection(level, branch)
        return col.query(
            query_embeddings=query_embeddings,
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )
