"""Classifier-based scope guard.

DORMANT BY DEFAULT — until `models/scope_classifier/model.pkl` exists,
`is_in_scope` raises `NotTrainedError` with an actionable message.

To activate:
    1. Add ≥50 labels to data/labels/scope_classifier.csv
    2. python scripts/train_scope_classifier.py
    3. Set SCOPE_GUARD=classifier in .env, restart the app

The model itself is a binary LogisticRegression on top of the same
sentence-transformers embeddings used for retrieval — that's why the
training script reuses `studybot.ingestion.embedder.Embedder`.
"""

from __future__ import annotations

import logging
from pathlib import Path

from studybot.retrieval.types import RetrievedChunk
from studybot.routing.scope_guard_base import NotTrainedError, ScopeVerdict

logger = logging.getLogger(__name__)

_DEFAULT_MODEL_PATH = Path("models/scope_classifier/model.pkl")
_DEFAULT_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class ClassifierGuard:
    """Wired guard. Loads model lazily on first prediction."""

    def __init__(
        self,
        model_path: str | Path | None = None,
        embedding_model: str | None = None,
    ) -> None:
        self.model_path = Path(model_path) if model_path is not None else _DEFAULT_MODEL_PATH
        self.embedding_model = embedding_model or _DEFAULT_EMBEDDING_MODEL
        self.trained: bool = self.model_path.is_file()
        self._model = None  # type: ignore[var-annotated]
        self._embedder = None  # type: ignore[var-annotated]
        if not self.trained:
            logger.warning(
                "ClassifierGuard initialised without a trained model at %s; "
                "is_in_scope() will raise NotTrainedError until training runs.",
                self.model_path,
            )

    def _load(self) -> None:
        import pickle  # nosec B403 — model file is produced by our own training script

        from studybot.ingestion.embedder import Embedder

        with self.model_path.open("rb") as f:
            self._model = pickle.load(f)  # nosec B301 — model is produced by our own training script
        self._embedder = Embedder(self.embedding_model)

    def is_in_scope(
        self,
        query: str,
        top_chunks: list[RetrievedChunk],  # noqa: ARG002 — classifier ignores retrieval
    ) -> ScopeVerdict:
        if not self.trained:
            raise NotTrainedError(
                "Classifier-based scope guard is enabled in config but no model "
                "has been trained. Run `python scripts/train_scope_classifier.py` "
                "or switch `SCOPE_GUARD=similarity`."
            )
        if self._model is None:
            self._load()

        vec = self._embedder.encode([query])  # type: ignore[union-attr]
        # predict_proba returns [[P(class=0), P(class=1)]]; class 1 = in_scope.
        proba = self._model.predict_proba(vec)[0]  # type: ignore[union-attr]
        p_in = float(proba[1])
        in_scope = p_in >= 0.5
        return ScopeVerdict(
            in_scope=in_scope,
            reason="in_scope" if in_scope else "classifier_low_proba",
            confidence=p_in,
        )
