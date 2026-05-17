"""FastAPI app entrypoint."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from studybot.api.ask import build_app_state
from studybot.api.ask import router as ask_router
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
    build_app_state(settings, app.state)
    yield


app = FastAPI(title="StudyBot", version="0.2.0", lifespan=lifespan)
app.include_router(ask_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
