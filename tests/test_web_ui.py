"""Phase 5 — web UI smoke tests (HTML served, dropdowns present, JS reachable)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from studybot.main import app


@pytest.fixture
def client() -> TestClient:
    tc = TestClient(app)
    tc.__enter__()
    yield tc
    tc.__exit__(None, None, None)


def test_index_served(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    assert "<!doctype html>" in r.text.lower()
    assert "StudyBot" in r.text


def test_index_has_form_controls(client: TestClient) -> None:
    r = client.get("/")
    html = r.text
    for fragment in (
        'id="ask-form"',
        'id="level"',
        'id="branch"',
        'id="model"',
        'id="query"',
        'value="tronc_commun"',
        'value="1bac"',
        'value="2bac"',
        'value="deepseek"',
        'value="openai"',
        'value="anglais"',
    ):
        assert fragment in html, f"missing fragment in index.html: {fragment}"


def test_static_js_served(client: TestClient) -> None:
    r = client.get("/static/app.js")
    assert r.status_code == 200
    assert 'fetch("/ask"' in r.text


def test_health_still_works(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
