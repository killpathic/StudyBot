"""Phase 4 — LLM factory + adapter contract."""

from __future__ import annotations

import pytest

from studybot.config import Settings
from studybot.llm.base import LLMClient
from studybot.llm.deepseek import DeepSeekClient
from studybot.llm.factory import get_client
from studybot.llm.openai import OpenAIClient


def test_factory_returns_deepseek(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "ds-test")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("DEFAULT_LLM", "deepseek")
    s = Settings()
    c = get_client("deepseek", s)
    assert isinstance(c, DeepSeekClient)
    assert c.name == "deepseek"
    assert isinstance(c, LLMClient)


def test_factory_returns_openai(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "ds-test")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("DEFAULT_LLM", "deepseek")
    s = Settings()
    c = get_client("openai", s)
    assert isinstance(c, OpenAIClient)
    assert c.name == "openai"
    assert isinstance(c, LLMClient)


def test_factory_rejects_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    s = Settings()
    with pytest.raises(ValueError, match="unknown LLM backend"):
        get_client("bogus", s)  # type: ignore[arg-type]


def test_factory_errors_when_key_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    # Build settings with deepseek key (needed by validator), then strip openai.
    monkeypatch.setenv("DEEPSEEK_API_KEY", "ds-test")
    monkeypatch.setenv("DEFAULT_LLM", "deepseek")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    with pytest.raises(ValueError, match="OPENAI_API_KEY is not set"):
        get_client("openai", s)
