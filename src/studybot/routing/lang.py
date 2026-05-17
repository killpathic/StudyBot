"""Language detection wrapper.

Three-way classification: fr | ar | other. Everything we ship to users is
in FR or AR; "other" triggers a French-language redirect message.
"""

from __future__ import annotations

from typing import Literal

from langdetect import DetectorFactory, LangDetectException, detect

# Make langdetect deterministic for tests.
DetectorFactory.seed = 0

Lang = Literal["fr", "ar", "other"]

_MIN_CHARS = 2


def detect_language(text: str) -> Lang:
    """Map free text to one of fr/ar/other.

    Empty, whitespace-only, or very short text → 'other'.
    """
    s = (text or "").strip()
    if len(s) < _MIN_CHARS:
        return "other"
    try:
        code = detect(s)
    except LangDetectException:
        return "other"
    if code.startswith("ar"):
        return "ar"
    if code == "fr":
        return "fr"
    return "other"
