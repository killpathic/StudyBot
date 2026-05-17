"""FastAPI app entrypoint.

`/health` is the only public route in Phase 1. Retrieval and `/ask` arrive
in later phases.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from studybot.config import Settings, get_settings


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def _log_startup_banner(settings: Settings, logger: logging.Logger) -> None:
    logger.info("StudyBot starting")
    for k, v in settings.masked_dump().items():
        logger.info("config %s=%s", k, v)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    _configure_logging(settings.log_level)
    logger = logging.getLogger("studybot")
    _log_startup_banner(settings, logger)
    app.state.settings = settings
    yield


app = FastAPI(title="StudyBot", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
