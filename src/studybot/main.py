"""FastAPI app entrypoint."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from studybot.api.ask import build_app_state
from studybot.api.ask import router as ask_router
from studybot.config import Settings, get_settings
from studybot.monitoring import metrics
from studybot.monitoring.logging_setup import setup_structured_logging

_STATIC_DIR = Path(__file__).resolve().parent / "web" / "static"


def _log_startup_banner(settings: Settings, logger: logging.Logger) -> None:
    logger.info("StudyBot starting")
    for k, v in settings.masked_dump().items():
        logger.info("config %s=%s", k, v)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_structured_logging(settings.log_dir, settings.log_level)
    logger = logging.getLogger("studybot")
    _log_startup_banner(settings, logger)
    app.state.settings = settings
    build_app_state(settings, app.state)
    yield


app = FastAPI(title="StudyBot", version="0.3.0", lifespan=lifespan)
app.include_router(ask_router)
app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(_STATIC_DIR / "index.html")


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics() -> Response:
    payload, content_type = metrics.render()
    return Response(content=payload, media_type=content_type)
