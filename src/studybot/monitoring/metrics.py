"""Prometheus metrics. One module-level registry; FastAPI mounts /metrics."""

from __future__ import annotations

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS_TOTAL = Counter(
    "studybot_requests_total",
    "Total /ask requests.",
    labelnames=("model", "level", "branch", "scope"),
)

REQUEST_LATENCY = Histogram(
    "studybot_request_latency_seconds",
    "End-to-end /ask latency.",
    labelnames=("model",),
    buckets=(0.1, 0.25, 0.5, 1, 2, 4, 8, 16, 32, 60),
)

REFUSALS_TOTAL = Counter(
    "studybot_refusals_total",
    "Out-of-scope / language-redirect refusals by reason.",
    labelnames=("reason",),
)

TOKENS_TOTAL = Counter(
    "studybot_tokens_total",
    "LLM tokens by direction and model.",
    labelnames=("kind", "model"),
)


def render() -> tuple[bytes, str]:
    """Return (payload, content_type) for /metrics."""
    return generate_latest(), CONTENT_TYPE_LATEST
