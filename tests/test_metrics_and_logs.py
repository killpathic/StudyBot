"""Phase 6 — metrics endpoint + structured request/drift logs."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from studybot.api import ask as ask_module
from studybot.main import app
from studybot.monitoring.logging_setup import setup_structured_logging
from studybot.retrieval.types import RetrievedChunk
from studybot.routing.scope_guard_base import ScopeVerdict


def _chunks() -> list[RetrievedChunk]:
    return [
        RetrievedChunk(
            id="1",
            text="present perfect …",
            score=0.82,
            metadata={"source": "x.pdf", "page": 1},
        )
    ]


class _FakeRetriever:
    def retrieve(self, query, *, level, branch, k):  # type: ignore[no-untyped-def]
        return _chunks()


class _FakeGuard:
    def __init__(self, in_scope: bool) -> None:
        self.in_scope = in_scope

    def is_in_scope(self, q, c):  # type: ignore[no-untyped-def]
        return ScopeVerdict(
            in_scope=self.in_scope,
            reason="in_scope" if self.in_scope else "low_similarity",
            confidence=0.82 if self.in_scope else 0.1,
        )


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    # Point logs at a tmp dir.
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs"))
    tc = TestClient(app)
    tc.__enter__()
    app.state.retriever = _FakeRetriever()
    app.state.scope_guard = _FakeGuard(in_scope=True)
    fake = MagicMock()
    fake.name = "deepseek"
    fake.model = "test-model"
    fake.complete.return_value = "answer."
    fake.last_usage = {"prompt_tokens": 11, "completion_tokens": 22, "total_tokens": 33}
    monkeypatch.setattr(ask_module, "get_client", lambda *_a, **_kw: fake)
    yield tc
    tc.__exit__(None, None, None)


def test_metrics_endpoint_serves_prometheus(client: TestClient) -> None:
    r = client.get("/metrics")
    assert r.status_code == 200
    assert "text/plain" in r.headers["content-type"]
    body = r.text
    # Names from monitoring/metrics.py
    assert "studybot_requests_total" in body
    assert "studybot_request_latency_seconds" in body


def test_metrics_increment_on_ask(client: TestClient) -> None:
    before = client.get("/metrics").text
    r = client.post(
        "/ask",
        json={
            "query": "Qu'est-ce que le present perfect ?",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "deepseek",
        },
    )
    assert r.status_code == 200
    after = client.get("/metrics").text
    # counter line for our specific labels appears
    assert 'studybot_tokens_total{kind="in",model="deepseek"}' in after
    assert "studybot_requests_total" in after
    # something changed
    assert before != after


def test_refusal_increments_refusals_counter(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.state.scope_guard = _FakeGuard(in_scope=False)
    r = client.post(
        "/ask",
        json={
            "query": "Donne-moi une recette de tagine.",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "deepseek",
        },
    )
    assert r.status_code == 200
    body = client.get("/metrics").text
    assert 'studybot_refusals_total{reason="low_similarity"}' in body


def test_request_log_written(client: TestClient, tmp_path: Path) -> None:
    log_dir = tmp_path / "logs"
    # Strip any existing file handlers from prior tests so this one is isolated.
    for name in ("studybot.request", "studybot.drift"):
        lg = logging.getLogger(name)
        for h in list(lg.handlers):
            lg.removeHandler(h)
    setup_structured_logging(log_dir)

    client.post(
        "/ask",
        json={
            "query": "Qu'est-ce que le present perfect ?",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "deepseek",
        },
    )
    # Force the handler buffer to flush.
    for h in logging.getLogger("studybot.request").handlers:
        h.flush()
    req_path = log_dir / "requests.jsonl"
    assert req_path.is_file()
    lines = [json.loads(ln) for ln in req_path.read_text().strip().splitlines() if ln.strip()]
    assert lines, "expected at least one request line"  # noqa: PT018
    last = lines[-1]
    assert last["level"] == "tronc_commun"
    assert last["branch"] == "anglais"
    assert last["model"] == "deepseek"
    assert last["scope_in"] is True
    assert last["tokens_in"] == 11
    assert last["tokens_out"] == 22


def test_drift_log_written_for_refusal(client: TestClient, tmp_path: Path) -> None:
    log_dir = tmp_path / "logs"
    for name in ("studybot.request", "studybot.drift"):
        lg = logging.getLogger(name)
        for h in list(lg.handlers):
            lg.removeHandler(h)
    setup_structured_logging(log_dir)
    app.state.scope_guard = _FakeGuard(in_scope=False)

    client.post(
        "/ask",
        json={
            "query": "Donne-moi une recette de tagine.",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "deepseek",
        },
    )
    for h in logging.getLogger("studybot.drift").handlers:
        h.flush()
    drift_path = log_dir / "drift.jsonl"
    assert drift_path.is_file()
    lines = [json.loads(ln) for ln in drift_path.read_text().strip().splitlines() if ln.strip()]
    assert lines
    last = lines[-1]
    assert last["scope_reason"] == "low_similarity"
    assert last["lang"] == "fr"
