"""DeepSeek adapter — OpenAI-compatible API.

Works with either the official DeepSeek endpoint (`api.deepseek.com/v1`) or
NVIDIA's NIM free-tier hosting (`integrate.api.nvidia.com/v1`). The base URL
and model come from settings.
"""

from __future__ import annotations

import logging

from studybot.llm.base import ChatMessage, LLMError
from studybot.llm.openai import OpenAIClient

logger = logging.getLogger(__name__)


class DeepSeekClient:
    """OpenAI-compatible adapter pointed at a DeepSeek host."""

    name = "deepseek"

    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        if not api_key:
            raise ValueError("DEEPSEEK_API_KEY is required to use the DeepSeek client")
        self.model = model
        # Delegate to the OpenAI client with a custom base_url.
        self._inner = OpenAIClient(api_key=api_key, model=model, base_url=base_url)
        self.last_usage: dict[str, int] = {}

    def complete(
        self,
        messages: list[ChatMessage],
        **kwargs: object,
    ) -> str:
        try:
            text = self._inner.complete(messages, **kwargs)
        except LLMError as e:
            # Re-wrap so error messages mention DeepSeek, not OpenAI.
            raise LLMError(f"DeepSeek call failed: {e}") from e.__cause__ or e
        self.last_usage = dict(self._inner.last_usage)
        return text
