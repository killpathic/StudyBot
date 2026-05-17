"""Phase 3 — ClassifierGuard (dormant) contract + factory wiring."""

from __future__ import annotations

import pytest

from studybot.config import Settings
from studybot.routing.scope_guard_base import NotTrainedError, ScopeGuard
from studybot.routing.scope_guard_classifier import ClassifierGuard
from studybot.routing.scope_guard_factory import make_scope_guard


def test_classifier_guard_satisfies_protocol(tmp_path: pytest.TempPathFactory) -> None:
    g = ClassifierGuard(model_path=tmp_path / "missing.pkl")  # type: ignore[operator]
    # runtime_checkable Protocol — must be structurally compatible.
    assert isinstance(g, ScopeGuard)


def test_classifier_untrained_raises_not_trained(tmp_path) -> None:
    g = ClassifierGuard(model_path=tmp_path / "missing.pkl")
    assert g.trained is False
    with pytest.raises(NotTrainedError):
        g.is_in_scope("any question", [])


def test_factory_returns_classifier_when_configured(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SCOPE_GUARD", "classifier")
    # Make absolutely sure no model file exists at the default path:
    monkeypatch.chdir(tmp_path)
    settings = Settings()
    guard = make_scope_guard(settings)
    assert isinstance(guard, ClassifierGuard)
    with pytest.raises(NotTrainedError):
        guard.is_in_scope("hello", [])


def test_factory_rejects_unknown_strategy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SCOPE_GUARD", "similarity")  # keep Settings valid
    settings = Settings()
    settings = settings.model_copy(update={"scope_guard": "bogus"})  # bypass validator
    with pytest.raises(ValueError, match="unknown scope_guard"):
        make_scope_guard(settings)


def _write_dummy_model(path, proba_in_scope: float) -> None:
    """Bypass real ML: monkeypatch self._load to attach a stub model."""
    path.write_bytes(b"\x80\x04N.")  # any non-empty bytes; we won't unpickle


class _StubModel:
    def __init__(self, proba_in_scope: float) -> None:
        self._p = proba_in_scope

    def predict_proba(self, X):  # type: ignore[no-untyped-def]
        return [[1.0 - self._p, self._p]]


class _StubEmbedder:
    def encode(self, texts):  # type: ignore[no-untyped-def]
        return [[0.0] * 8 for _ in texts]


def test_classifier_returns_verdict_when_model_present(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model_path = tmp_path / "model.pkl"
    _write_dummy_model(model_path, proba_in_scope=0.8)
    guard = ClassifierGuard(model_path=model_path)
    assert guard.trained is True

    def fake_load(self):  # type: ignore[no-untyped-def]
        self._model = _StubModel(0.8)
        self._embedder = _StubEmbedder()

    monkeypatch.setattr(ClassifierGuard, "_load", fake_load)
    verdict = guard.is_in_scope("Explique le present perfect.", [])
    assert verdict.in_scope is True
    assert verdict.reason == "in_scope"
    assert verdict.confidence == pytest.approx(0.8)


def test_classifier_returns_low_proba_when_below_threshold(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model_path = tmp_path / "model.pkl"
    _write_dummy_model(model_path, proba_in_scope=0.15)
    guard = ClassifierGuard(model_path=model_path)

    def fake_load(self):  # type: ignore[no-untyped-def]
        self._model = _StubModel(0.15)
        self._embedder = _StubEmbedder()

    monkeypatch.setattr(ClassifierGuard, "_load", fake_load)
    verdict = guard.is_in_scope("recette de tagine", [])
    assert verdict.in_scope is False
    assert verdict.reason == "classifier_low_proba"
