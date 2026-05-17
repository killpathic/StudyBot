"""Lazy-loaded multilingual sentence embedder.

The sentence-transformers model is several hundred MB. We instantiate it on
first use and cache the instance for the rest of the process lifetime.

Tests mock `Embedder` rather than downloading the real model.
"""

from __future__ import annotations

import logging
from functools import cached_property

logger = logging.getLogger(__name__)


class Embedder:
    """Thin wrapper around sentence-transformers."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    @cached_property
    def _model(self):  # type: ignore[no-untyped-def]
        # Imported lazily so the import cost is paid only when ingestion runs.
        from sentence_transformers import SentenceTransformer

        logger.info("loading embedding model: %s", self.model_name)
        return SentenceTransformer(self.model_name)

    @cached_property
    def max_seq_length(self) -> int:
        return int(getattr(self._model, "max_seq_length", 128))

    def encode(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self._model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        return [v.tolist() for v in vectors]

    def tokenize(self, text: str) -> list[int]:
        """Token IDs from the model's tokenizer. Used by the chunker."""
        tokenizer = self._model.tokenizer
        return tokenizer.encode(text, add_special_tokens=False)

    def detokenize(self, token_ids: list[int]) -> str:
        tokenizer = self._model.tokenizer
        return tokenizer.decode(token_ids, skip_special_tokens=True)
