"""Shared pytest fixtures.

The default fixture seeds env vars so `Settings()` instantiates without a
real `.env` (e.g. on CI). Individual tests can override via monkeypatch.
"""

from __future__ import annotations

import pytest

DUMMY_DEEPSEEK_KEY = "ds-test-key-not-real"
DUMMY_OPENAI_KEY = "sk-test-key-not-real"


@pytest.fixture(autouse=True)
def _env_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", DUMMY_DEEPSEEK_KEY)
    monkeypatch.setenv("OPENAI_API_KEY", DUMMY_OPENAI_KEY)
    monkeypatch.setenv("DEFAULT_LLM", "deepseek")
    monkeypatch.setenv("SCOPE_GUARD", "similarity")
