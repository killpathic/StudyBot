#!/usr/bin/env python3
"""Bulk-ingest every PDF listed in `data/pdfs/manifest.yaml`.

Used as the `cmd` of the DVC `ingest` stage. Exits non-zero on the first
ingestion rejection so DVC marks the stage as failed.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import yaml  # noqa: E402

from studybot.config import get_settings  # noqa: E402
from studybot.ingestion.converters import (  # noqa: E402
    ConversionError,
    UnsupportedFormatError,
    ensure_pdf,
)
from studybot.ingestion.loader import IngestionError  # noqa: E402
from studybot.ingestion.pipeline import ingest_pdf  # noqa: E402
from studybot.mlops.tracking import log_ingest_run  # noqa: E402

CACHE_DIR = ROOT / ".studybot-local" / "converted"

DEFAULT_MANIFEST = ROOT / "data" / "pdfs" / "manifest.yaml"
PDF_ROOT = ROOT / "data" / "pdfs"


_ALLOWED_TYPES = {"lesson", "exam", "exercice", "mixed"}


def _load_manifest(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"manifest not found: {path}")
    raw = yaml.safe_load(path.read_text()) or {}
    entries = raw.get("pdfs") or []
    if not isinstance(entries, list):
        raise ValueError(f"manifest 'pdfs' must be a list, got {type(entries).__name__}")
    for i, e in enumerate(entries):
        for k in ("file", "level", "branch"):
            if k not in e:
                raise ValueError(f"manifest entry {i} is missing '{k}': {e!r}")
        t = e.get("type", "lesson")
        if t not in _ALLOWED_TYPES:
            raise ValueError(
                f"manifest entry {i} has invalid type {t!r}; allowed: {sorted(_ALLOWED_TYPES)}"
            )
        e["type"] = t  # normalize default
    return entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    parser.add_argument("--no-mlflow", action="store_true", help="Skip MLflow logging.")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    logger = logging.getLogger("studybot.ingest_all")

    settings = get_settings()
    entries = _load_manifest(Path(args.manifest))
    if not entries:
        logger.info("manifest is empty; nothing to ingest")
        print(json.dumps({"ingested": [], "skipped": [], "total": 0}, indent=2))
        return 0

    ingested: list[dict] = []
    for entry in entries:
        input_path = PDF_ROOT / entry["file"]
        level = entry["level"]
        branch = entry["branch"]
        doc_type = entry["type"]
        logger.info(
            "ingesting %s → level=%s branch=%s type=%s", input_path, level, branch, doc_type
        )
        try:
            pdf_path, display_name = ensure_pdf(input_path, cache_dir=CACHE_DIR)
        except (ConversionError, UnsupportedFormatError) as e:
            logger.error("conversion failed for %s: %s", input_path.name, e)
            print(
                json.dumps({"error": type(e).__name__, "file": entry["file"], "message": str(e)}),
                file=sys.stderr,
            )
            return 2
        try:
            result = ingest_pdf(
                pdf_path,
                level=level,
                branch=branch,
                settings=settings,
                doc_type=doc_type,
                source_name=display_name,
            )
        except IngestionError as e:
            logger.error("rejected %s: %s", input_path.name, e)
            print(
                json.dumps({"error": type(e).__name__, "file": entry["file"], "message": str(e)}),
                file=sys.stderr,
            )
            return 2
        run_id: str | None = None
        if not args.no_mlflow:
            run_id = log_ingest_run(
                tracking_uri=settings.mlflow_tracking_uri,
                pdf_path=input_path,
                level=level,
                branch=branch,
                chunk_size=settings.chunk_size,
                chunk_overlap=settings.chunk_overlap,
                embedding_model=settings.embedding_model,
                result=result,
            )
        payload = asdict(result)
        payload["mlflow_run_id"] = run_id
        ingested.append(payload)

    print(json.dumps({"ingested": ingested, "total": len(ingested)}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
