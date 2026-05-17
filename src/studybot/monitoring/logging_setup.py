"""Structured logging setup.

stdout gets the human-readable format; `data/logs/requests.jsonl` gets one
JSON line per record on a dedicated "studybot.request" logger.
"""

from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

from pythonjsonlogger.json import JsonFormatter


def setup_structured_logging(log_dir: str | Path, level: str = "INFO") -> None:
    """Idempotent — safe to call twice (e.g. by tests + lifespan)."""
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)

    # Root logger: stdout, human-readable.
    root = logging.getLogger()
    root.setLevel(level)
    if not any(getattr(h, "_studybot_stdout", False) for h in root.handlers):
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        handler._studybot_stdout = True  # type: ignore[attr-defined]
        root.addHandler(handler)

    # Request logger: JSON to requests.jsonl. Does NOT propagate to root.
    req_logger = logging.getLogger("studybot.request")
    req_logger.setLevel(logging.INFO)
    req_logger.propagate = False
    if not any(getattr(h, "_studybot_request_file", False) for h in req_logger.handlers):
        file_handler = logging.handlers.RotatingFileHandler(
            log_dir / "requests.jsonl",
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(
            JsonFormatter("%(asctime)s %(levelname)s %(message)s", rename_fields={"asctime": "ts"})
        )
        file_handler._studybot_request_file = True  # type: ignore[attr-defined]
        req_logger.addHandler(file_handler)

    # Drift logger: JSON to drift.jsonl.
    drift_logger = logging.getLogger("studybot.drift")
    drift_logger.setLevel(logging.INFO)
    drift_logger.propagate = False
    if not any(getattr(h, "_studybot_drift_file", False) for h in drift_logger.handlers):
        file_handler = logging.handlers.RotatingFileHandler(
            log_dir / "drift.jsonl",
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(
            JsonFormatter("%(asctime)s %(levelname)s %(message)s", rename_fields={"asctime": "ts"})
        )
        file_handler._studybot_drift_file = True  # type: ignore[attr-defined]
        drift_logger.addHandler(file_handler)
