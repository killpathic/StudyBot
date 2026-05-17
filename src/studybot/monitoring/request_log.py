"""Per-request structured-log helpers."""

from __future__ import annotations

import logging
from typing import Any

_req = logging.getLogger("studybot.request")
_drift = logging.getLogger("studybot.drift")


def log_request(**fields: Any) -> None:
    """Emit a JSON record for one /ask call."""
    _req.info("request", extra=fields)


def log_drift(**fields: Any) -> None:
    """Emit a JSON record for one out-of-scope outcome."""
    _drift.info("drift", extra=fields)
