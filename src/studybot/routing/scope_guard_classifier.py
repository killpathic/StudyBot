"""Classifier-based scope guard — Track B, **DORMANT**.

This file exists so the strategy slot is real: the interface, the registry
entry in the factory, and the env switch are all wired. What is NOT here is
a trained model. Until `scripts/train_scope_classifier.py` (Phase 7) produces
`models/scope_classifier/model.pkl`, `is_in_scope` raises NotTrainedError.

We do not generate synthetic labels. We do not pretend the classifier works.
The honest design is "wired and dormant".
"""

from __future__ import annotations

import logging
from pathlib import Path

from studybot.retrieval.types import RetrievedChunk
from studybot.routing.scope_guard_base import NotTrainedError, ScopeVerdict

logger = logging.getLogger(__name__)

_DEFAULT_MODEL_PATH = Path("models/scope_classifier/model.pkl")


class ClassifierGuard:
    """Wired scope-guard implementation that fails loud until a model exists."""

    def __init__(self, model_path: str | Path | None = None) -> None:
        self.model_path = Path(model_path) if model_path is not None else _DEFAULT_MODEL_PATH
        self.trained: bool = self.model_path.is_file()
        self._model = None
        if not self.trained:
            logger.warning(
                "ClassifierGuard initialised without a trained model at %s; "
                "is_in_scope() will raise NotTrainedError until training runs.",
                self.model_path,
            )

    def is_in_scope(
        self,
        query: str,  # noqa: ARG002 — interface parity; real impl will use it
        top_chunks: list[RetrievedChunk],  # noqa: ARG002 — same
    ) -> ScopeVerdict:
        if not self.trained:
            raise NotTrainedError(
                "Classifier-based scope guard is enabled in config but no model "
                "has been trained. Run `python scripts/train_scope_classifier.py` "
                "or switch `SCOPE_GUARD=similarity`."
            )
        # Phase 7 fills this in: load self._model lazily, embed query, predict.
        raise NotTrainedError("ClassifierGuard prediction path is not implemented yet (Phase 7).")
