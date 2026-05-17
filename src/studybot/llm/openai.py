"""OpenAI Chat Completions adapter."""

from __future__ import annotations

import logging

from studybot.llm.base import ChatMessage, LLMError

logger = logging.getLogger(__name__)


class OpenAIClient:
    """Thin wrapper around `openai.OpenAI`. SDK is imported lazily."""

    name = "openai"

    def __init__(self, api_key: str, model: str, base_url: str | None = None) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required to use the OpenAI client")
        self.model = model
        self._api_key = api_key
        self._base_url = base_url
        self._client = None
        # Populated by complete(); read by the route handler for metrics/logs.
        self.last_usage: dict[str, int] = {}

    def _get_client(self):  # type: ignore[no-untyped-def]
        if self._client is None:
            from openai import OpenAI

            self._client = OpenAI(api_key=self._api_key, base_url=self._base_url)
        return self._client

    def complete(
        self,
        messages: list[ChatMessage],
        *,
        temperature: float = 0.2,
        max_tokens: int = 800,
        **_: object,
    ) -> str:
        client = self._get_client()
        try:
            resp = client.chat.completions.create(
                model=self.model,
                messages=messages,  # type: ignore[arg-type]
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as e:  # noqa: BLE001 — wrap all SDK errors
            raise LLMError(f"OpenAI call failed: {e}") from e
        choice = resp.choices[0]
        usage = getattr(resp, "usage", None)
        self.last_usage = {
            "prompt_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
            "completion_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
            "total_tokens": int(getattr(usage, "total_tokens", 0) or 0),
        }
        return (choice.message.content or "").strip()
