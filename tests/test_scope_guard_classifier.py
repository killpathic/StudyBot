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
