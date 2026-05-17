"""Phase 1 API tests: /health + secret masking."""

from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from studybot.config import get_settings
from studybot.main import _log_startup_banner, app

from .conftest import DUMMY_DEEPSEEK_KEY, DUMMY_OPENAI_KEY


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_settings_load() -> None:
    s = get_settings()
    assert s.default_llm == "deepseek"
    assert s.scope_guard == "similarity"
    assert 0.0 <= s.scope_similarity_threshold <= 1.0


def test_masked_dump_redacts_secrets() -> None:
    s = get_settings()
    dump = s.masked_dump()
    assert dump["deepseek_api_key"] == "***"
    assert dump["openai_api_key"] == "***"
    for v in dump.values():
        assert DUMMY_DEEPSEEK_KEY not in str(v)
        assert DUMMY_OPENAI_KEY not in str(v)


def test_no_secrets_in_startup_log(caplog: pytest.LogCaptureFixture) -> None:
    s = get_settings()
    logger = logging.getLogger("studybot")
    with caplog.at_level(logging.INFO, logger="studybot"):
        _log_startup_banner(s, logger)
    blob = "\n".join(rec.message for rec in caplog.records)
    assert DUMMY_DEEPSEEK_KEY not in blob
    assert DUMMY_OPENAI_KEY not in blob
    assert "config default_llm=deepseek" in blob


def test_default_llm_requires_matching_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("DEFAULT_LLM", "deepseek")
    # Import inside to ensure fresh env read.
    from studybot.config import Settings

    with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
        Settings(_env_file=None)
