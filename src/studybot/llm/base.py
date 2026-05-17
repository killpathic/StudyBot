"""LLM adapter protocol + shared types.

All adapters expose the same `complete(messages) -> str` surface so the API
layer can swap backends per request without conditionals.
"""

from __future__ import annotations

from typing import Literal, Protocol, TypedDict, runtime_checkable


class ChatMessage(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class LLMError(RuntimeError):
    """Wraps any provider-side failure so callers can pattern-match on one type."""


@runtime_checkable
class LLMClient(Protocol):
    """The contract every backend adapter must satisfy."""

    name: str
    model: str

    def complete(self, messages: list[ChatMessage], **kwargs: object) -> str: ...
