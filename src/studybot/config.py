"""Application configuration.

Loaded from environment variables (and `.env` if present). Secrets are wrapped
in `SecretStr` so they never appear in `repr()` or default log output.

See `.env.example` for the full list of variables.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LlmName = Literal["deepseek", "openai"]
ScopeGuardName = Literal["similarity", "classifier"]


class Settings(BaseSettings):
    """Strongly-typed app config.

    Instantiate once at startup. Treat as immutable thereafter.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- LLM backends ---
    deepseek_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None
    default_llm: LlmName = "deepseek"

    # DeepSeek API is OpenAI-compatible. Default endpoint is NVIDIA NIM
    # (free-tier DeepSeek hosting); override to https://api.deepseek.com/v1 for
    # direct DeepSeek, or any other OpenAI-compatible host.
    deepseek_base_url: str = "https://integrate.api.nvidia.com/v1"
    deepseek_model: str = "deepseek-ai/deepseek-v4-flash"
    # The "openai" adapter is also OpenAI-SDK-compatible. Default points at
    # OpenRouter so the same client speaks to any of its hosted models. Set
    # OPENAI_BASE_URL="" (or unset) and use OPENAI_MODEL=gpt-4o-mini for direct
    # OpenAI access. OPENAI_API_KEY holds the OpenRouter key in the default
    # config.
    openai_base_url: str = "https://openrouter.ai/api/v1"
    openai_model: str = "openai/gpt-4o-mini"

    # --- Scope guard ---
    scope_guard: ScopeGuardName = "similarity"
    scope_similarity_threshold: float = Field(default=0.35, ge=0.0, le=1.0)

    # --- Retrieval ---
    retrieval_top_k: int = Field(default=5, ge=1, le=50)
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # --- Ingestion ---
    chunk_size: int = Field(default=500, ge=50, le=4096)
    chunk_overlap: int = Field(default=50, ge=0, le=512)
    max_pdf_mb: int = Field(default=50, ge=1, le=500)
    max_pdf_pages: int = Field(default=500, ge=1, le=10_000)

    # --- Paths ---
    chroma_dir: Path = Path("./data/chroma")
    pdf_dir: Path = Path("./data/pdfs")
    log_dir: Path = Path("./data/logs")
    mlflow_tracking_uri: str = "./mlruns"

    # --- App ---
    app_host: str = "0.0.0.0"  # nosec B104 — binding inside container; host network firewalled
    app_port: int = Field(default=8000, ge=1, le=65535)
    log_level: str = "INFO"

    @field_validator("log_level")
    @classmethod
    def _upper_log_level(cls, v: str) -> str:
        v = v.upper()
        if v not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError(f"invalid log_level: {v}")
        return v

    @model_validator(mode="after")
    def _require_key_for_default_llm(self) -> Settings:
        key = self.deepseek_api_key if self.default_llm == "deepseek" else self.openai_api_key
        if key is None or not key.get_secret_value():
            env_var = f"{self.default_llm.upper()}_API_KEY"
            raise ValueError(f"default_llm={self.default_llm!r} but {env_var} is not set")
        return self

    def masked_dump(self) -> dict[str, object]:
        """Config snapshot safe for logging. Secrets are redacted to a fixed token."""
        REDACTED = "***"
        out: dict[str, object] = {}
        for name, value in self.model_dump().items():
            if isinstance(self.__dict__.get(name), SecretStr):
                out[name] = REDACTED if self.__dict__[name].get_secret_value() else None
            elif isinstance(value, Path):
                out[name] = str(value)
            else:
                out[name] = value
        return out


def get_settings() -> Settings:
    """Factory. Kept as a function so tests can monkeypatch the env first."""
    return Settings()
