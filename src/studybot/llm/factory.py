"""LLM adapter registry."""

from __future__ import annotations

from typing import Literal

from studybot.config import Settings
from studybot.llm.base import LLMClient
from studybot.llm.deepseek import DeepSeekClient
from studybot.llm.openai import OpenAIClient

LlmName = Literal["deepseek", "openai"]


def get_client(name: LlmName, settings: Settings) -> LLMClient:
    """Construct the requested LLM client. Raises if the matching key is unset."""
    if name == "deepseek":
        key = settings.deepseek_api_key
        if key is None or not key.get_secret_value():
            raise ValueError("DEEPSEEK_API_KEY is not set")
        return DeepSeekClient(
            api_key=key.get_secret_value(),
            model=settings.deepseek_model,
            base_url=settings.deepseek_base_url,
        )
    if name == "openai":
        key = settings.openai_api_key
        if key is None or not key.get_secret_value():
            raise ValueError("OPENAI_API_KEY is not set")
        return OpenAIClient(
            api_key=key.get_secret_value(),
            model=settings.openai_model,
            base_url=settings.openai_base_url or None,
        )
    raise ValueError(f"unknown LLM backend: {name!r}")
