"""Pydantic models for the /ask endpoint."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    level: str = Field(min_length=1, max_length=64)
    branch: str = Field(min_length=1, max_length=64)
    model: Literal["deepseek", "openai"] = "deepseek"


class Citation(BaseModel):
    source: str
    page: int | str
    score: float


class ScopeVerdictOut(BaseModel):
    in_scope: bool
    reason: str
    confidence: float


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    lang: Literal["fr", "ar", "other"]
    model_used: str | None  # None when no LLM was called (refusal path)
    scope_verdict: ScopeVerdictOut
