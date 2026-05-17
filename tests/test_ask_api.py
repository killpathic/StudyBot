"""Phase 4 — /ask endpoint integration tests with mocked LLMs."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from studybot.api import ask as ask_module
from studybot.api.ask import build_app_state
from studybot.config import get_settings
from studybot.main import app
from studybot.retrieval.types import RetrievedChunk
from studybot.routing.scope_guard_base import NotTrainedError, ScopeVerdict


class _FakeRetriever:
    def __init__(self, chunks: list[RetrievedChunk]) -> None:
        self._chunks = chunks
        self.calls: list[dict] = []

    def retrieve(self, query: str, *, level: str, branch: str, k: int) -> list[RetrievedChunk]:
        self.calls.append({"query": query, "level": level, "branch": branch, "k": k})
        return self._chunks


class _FakeGuard:
    def __init__(self, verdict: ScopeVerdict, raise_not_trained: bool = False) -> None:
        self.verdict = verdict
        self.raise_not_trained = raise_not_trained
        self.calls = 0

    def is_in_scope(self, query, chunks):  # type: ignore[no-untyped-def]
        self.calls += 1
        if self.raise_not_trained:
            raise NotTrainedError("dormant")
        return self.verdict


def _make_chunks() -> list[RetrievedChunk]:
    return [
        RetrievedChunk(
            id="1",
            text="The present perfect tense is used to express…",
            score=0.82,
            metadata={"source": "tc-anglais-lesson-01.pdf", "page": 4},
        ),
        RetrievedChunk(
            id="2",
            text="Use 'have' or 'has' plus a past participle.",
            score=0.71,
            metadata={"source": "tc-anglais-lesson-01.pdf", "page": 5},
        ),
    ]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """A TestClient with retriever / scope guard / LLM all swapped to fakes."""
    # The lifespan runs build_app_state which constructs the real Embedder /
    # ChromaStore (lazy). We let it run; then we overwrite state with fakes.
    tc = TestClient(app)
    # Force startup by entering the context.
    tc.__enter__()
    app.state.retriever = _FakeRetriever(_make_chunks())
    app.state.scope_guard = _FakeGuard(
        ScopeVerdict(in_scope=True, reason="in_scope", confidence=0.82)
    )

    # Swap the LLM factory used by the route at import-time.
    fake_client = MagicMock()
    fake_client.name = "deepseek"
    fake_client.model = "deepseek-ai/deepseek-r1"
    fake_client.complete.return_value = (
        "Le present perfect exprime une action liée au présent. "
        "[source: tc-anglais-lesson-01.pdf, page 4]"
    )
    monkeypatch.setattr(ask_module, "get_client", lambda name, settings: fake_client)
    app.state._fake_llm = fake_client  # for assertions
    yield tc
    tc.__exit__(None, None, None)


def test_ask_happy_path_fr(client: TestClient) -> None:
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
    body = r.json()
    assert body["lang"] == "fr"
    assert body["scope_verdict"]["in_scope"] is True
    assert body["model_used"] == "deepseek:deepseek-ai/deepseek-r1"
    assert body["citations"]
    assert body["citations"][0]["source"] == "tc-anglais-lesson-01.pdf"
    assert app.state._fake_llm.complete.call_count == 1


def test_ask_happy_path_ar(client: TestClient) -> None:
    r = client.post(
        "/ask",
        json={
            "query": "ما هو زمن المضارع التام في الإنجليزية؟",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "deepseek",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["lang"] == "ar"
    assert body["scope_verdict"]["in_scope"] is True


def test_ask_off_scope_does_not_call_llm(client: TestClient) -> None:
    app.state.scope_guard = _FakeGuard(
        ScopeVerdict(in_scope=False, reason="low_similarity", confidence=0.1)
    )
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
    body = r.json()
    assert body["scope_verdict"]["in_scope"] is False
    assert body["scope_verdict"]["reason"] == "low_similarity"
    assert body["citations"] == []
    assert body["model_used"] is None
    assert app.state._fake_llm.complete.call_count == 0


def test_ask_english_query_returns_fr_redirect(client: TestClient) -> None:
    r = client.post(
        "/ask",
        json={
            "query": "What is the present perfect tense in English grammar?",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "deepseek",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["lang"] == "other"
    assert body["scope_verdict"]["reason"] == "language_unsupported"
    assert body["model_used"] is None
    assert app.state._fake_llm.complete.call_count == 0


def test_ask_openai_routes_to_openai(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    openai_mock = MagicMock()
    openai_mock.name = "openai"
    openai_mock.model = "gpt-4o-mini"
    openai_mock.complete.return_value = "OpenAI answer. [source: x.pdf, page 1]"

    def factory(name, settings):  # type: ignore[no-untyped-def]
        return openai_mock if name == "openai" else app.state._fake_llm

    monkeypatch.setattr(ask_module, "get_client", factory)
    r = client.post(
        "/ask",
        json={
            "query": "Qu'est-ce que c'est ?",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "openai",
        },
    )
    assert r.status_code == 200
    assert r.json()["model_used"] == "openai:gpt-4o-mini"
    assert openai_mock.complete.call_count == 1


def test_ask_classifier_not_trained_returns_503(client: TestClient) -> None:
    app.state.scope_guard = _FakeGuard(
        ScopeVerdict(in_scope=False, reason="", confidence=0.0), raise_not_trained=True
    )
    r = client.post(
        "/ask",
        json={
            "query": "Quoi que ce soit en français.",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "deepseek",
        },
    )
    assert r.status_code == 503
    assert "classifieur" in r.json()["detail"].lower() or "classif" in r.json()["detail"].lower()


def test_ask_missing_key_returns_400(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(name, settings):  # type: ignore[no-untyped-def]
        raise ValueError("OPENAI_API_KEY is not set")

    monkeypatch.setattr(ask_module, "get_client", boom)
    r = client.post(
        "/ask",
        json={
            "query": "Question valide.",
            "level": "tronc_commun",
            "branch": "anglais",
            "model": "openai",
        },
    )
    assert r.status_code == 400
    assert "OPENAI_API_KEY" in r.json()["detail"]


def test_health_still_works(client: TestClient) -> None:
    # Sanity: the existing /health endpoint isn't broken by the new router.
    assert client.get("/health").json() == {"status": "ok"}


# Quiet unused-import false-positive
_ = (build_app_state, get_settings)
