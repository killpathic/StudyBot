"""POST /ask — the single end-user endpoint.

Pipeline:
  1. detect language; English / other → polite French redirect, no retrieval.
  2. retrieve top-k from the (level, branch) collection.
  3. scope guard. If out of scope → return refusal, never call the LLM.
  4. NotTrainedError (Phase 7 dormant guard) → HTTP 503.
  5. call the LLM via factory.
  6. derive citations from retrieved chunks (NOT from LLM output).
"""

from __future__ import annotations

import logging
import time

from fastapi import APIRouter, HTTPException, Request

from studybot.api.schemas import (
    AskRequest,
    AskResponse,
    Citation,
    ScopeVerdictOut,
)
from studybot.ingestion.embedder import Embedder
from studybot.ingestion.store import ChromaStore
from studybot.llm.base import LLMError
from studybot.llm.factory import get_client
from studybot.llm.prompts import format_user_turn, system_prompt
from studybot.monitoring import metrics
from studybot.monitoring.request_log import log_drift, log_request
from studybot.retrieval.retriever import Retriever
from studybot.retrieval.types import RetrievedChunk
from studybot.routing import messages_ar, messages_fr
from studybot.routing.lang import detect_language
from studybot.routing.scope_guard_base import NotTrainedError, ScopeVerdict
from studybot.routing.scope_guard_factory import make_scope_guard

logger = logging.getLogger(__name__)
router = APIRouter()


def _refusal_response(
    text: str,
    lang: str,
    verdict: ScopeVerdict,
) -> AskResponse:
    return AskResponse(
        answer=text,
        citations=[],
        lang=lang,  # type: ignore[arg-type]
        model_used=None,
        scope_verdict=ScopeVerdictOut(
            in_scope=verdict.in_scope,
            reason=verdict.reason,
            confidence=verdict.confidence,
        ),
    )


def _citations_from_chunks(chunks: list[RetrievedChunk]) -> list[Citation]:
    seen: set[tuple[str, object]] = set()
    out: list[Citation] = []
    for c in chunks:
        src = str(c.metadata.get("source", "unknown"))
        page = c.metadata.get("page", "?")
        key = (src, page)
        if key in seen:
            continue
        seen.add(key)
        out.append(Citation(source=src, page=page, score=c.score))  # type: ignore[arg-type]
    return out


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, request: Request) -> AskResponse:
    settings = request.app.state.settings
    retriever: Retriever = request.app.state.retriever
    scope_guard = request.app.state.scope_guard
    t0 = time.perf_counter()

    lang = detect_language(req.query)

    # 1) Language: only FR/AR are supported. Redirect everything else in FR.
    if lang == "other":
        verdict = ScopeVerdict(in_scope=False, reason="language_unsupported", confidence=0.0)
        resp = _refusal_response(messages_fr.LANG_REDIRECT, lang, verdict)
        _record(req, lang, verdict, None, t0, tokens_in=0, tokens_out=0, drift=True)
        return resp

    # 2) Retrieve top-k.
    chunks = retriever.retrieve(
        req.query, level=req.level, branch=req.branch, k=settings.retrieval_top_k
    )

    # 3) Scope guard.
    try:
        verdict = scope_guard.is_in_scope(req.query, chunks)
    except NotTrainedError as e:
        msg = messages_ar.CLASSIFIER_UNTRAINED if lang == "ar" else messages_fr.CLASSIFIER_UNTRAINED
        raise HTTPException(status_code=503, detail=msg) from e

    if not verdict.in_scope:
        text = messages_ar.LOW_SIMILARITY if lang == "ar" else messages_fr.LOW_SIMILARITY
        resp = _refusal_response(text, lang, verdict)
        _record(req, lang, verdict, None, t0, tokens_in=0, tokens_out=0, drift=True)
        return resp

    # 4) Call LLM. Mismatched key → 400 with clear message.
    try:
        client = get_client(req.model, settings)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e

    messages = [
        {"role": "system", "content": system_prompt(lang)},
        {"role": "user", "content": format_user_turn(req.query, chunks)},
    ]
    try:
        answer = client.complete(messages)
    except LLMError as e:
        logger.exception("LLM call failed")
        raise HTTPException(status_code=502, detail=f"LLM backend error: {e}") from e

    usage = getattr(client, "last_usage", {}) or {}
    tokens_in = int(usage.get("prompt_tokens", 0))
    tokens_out = int(usage.get("completion_tokens", 0))

    resp = AskResponse(
        answer=answer,
        citations=_citations_from_chunks(chunks),
        lang=lang,  # type: ignore[arg-type]
        model_used=f"{client.name}:{client.model}",
        scope_verdict=ScopeVerdictOut(
            in_scope=verdict.in_scope, reason=verdict.reason, confidence=verdict.confidence
        ),
    )
    _record(req, lang, verdict, client.name, t0, tokens_in=tokens_in, tokens_out=tokens_out)
    return resp


def _record(
    req: AskRequest,
    lang: str,
    verdict: ScopeVerdict,
    model_used: str | None,
    t0: float,
    *,
    tokens_in: int,
    tokens_out: int,
    drift: bool = False,
) -> None:
    latency = time.perf_counter() - t0
    scope_label = "in_scope" if verdict.in_scope else verdict.reason
    model_label = model_used or "none"

    metrics.REQUESTS_TOTAL.labels(
        model=model_label, level=req.level, branch=req.branch, scope=scope_label
    ).inc()
    metrics.REQUEST_LATENCY.labels(model=model_label).observe(latency)
    if not verdict.in_scope:
        metrics.REFUSALS_TOTAL.labels(reason=verdict.reason or "unknown").inc()
    if tokens_in:
        metrics.TOKENS_TOTAL.labels(kind="in", model=model_label).inc(tokens_in)
    if tokens_out:
        metrics.TOKENS_TOTAL.labels(kind="out", model=model_label).inc(tokens_out)

    log_request(
        level=req.level,
        branch=req.branch,
        model=model_label,
        lang=lang,
        latency_ms=round(latency * 1000, 2),
        scope_in=verdict.in_scope,
        scope_reason=verdict.reason,
        scope_confidence=round(verdict.confidence, 4),
        tokens_in=tokens_in,
        tokens_out=tokens_out,
    )
    if drift:
        log_drift(
            level=req.level,
            branch=req.branch,
            lang=lang,
            query=req.query[:200],  # bounded; full query is sensitive
            scope_reason=verdict.reason,
            scope_confidence=round(verdict.confidence, 4),
        )


def build_app_state(settings, app_state) -> None:  # type: ignore[no-untyped-def]
    """Wire heavy singletons onto app.state. Called from main.py lifespan.

    Embedder + ChromaStore are constructed once and reused across requests.
    """
    embedder = Embedder(settings.embedding_model)
    store = ChromaStore(settings.chroma_dir)
    app_state.embedder = embedder
    app_state.store = store
    app_state.retriever = Retriever(store=store, embedder=embedder)
    app_state.scope_guard = make_scope_guard(settings)
