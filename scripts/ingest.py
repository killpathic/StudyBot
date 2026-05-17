#!/usr/bin/env python3
"""CLI: ingest a PDF into the per-(level,branch) ChromaDB collection.

Example:
    python scripts/ingest.py data/pdfs/svt.pdf --level=2bac --branch=svt
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from dataclasses import asdict
from pathlib import Path

# Allow running as `python scripts/ingest.py` from repo root.
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from studybot.config import get_settings  # noqa: E402
from studybot.ingestion.loader import IngestionError  # noqa: E402
from studybot.ingestion.pipeline import ingest_pdf  # noqa: E402
from studybot.mlops.tracking import log_ingest_run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest a PDF into the StudyBot index.")
    parser.add_argument("pdf", help="Path to the PDF file.")
    parser.add_argument("--level", required=True, help="e.g. tronc_commun, 1bac, 2bac")
    parser.add_argument("--branch", required=True, help="e.g. sm, pc, svt, lettres, economie")
    parser.add_argument(
        "--type",
        dest="doc_type",
        default="lesson",
        choices=["lesson", "exam", "exercice", "mixed"],
        help="Document type for metadata filtering (default: lesson).",
    )
    parser.add_argument(
        "--no-mlflow", action="store_true", help="Skip MLflow logging for this run."
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    settings = get_settings()
    try:
        result = ingest_pdf(
            args.pdf,
            level=args.level,
            branch=args.branch,
            settings=settings,
            doc_type=args.doc_type,
        )
    except IngestionError as e:
        print(json.dumps({"error": type(e).__name__, "message": str(e)}), file=sys.stderr)
        return 2

    run_id: str | None = None
    if not args.no_mlflow:
        run_id = log_ingest_run(
            tracking_uri=settings.mlflow_tracking_uri,
            pdf_path=args.pdf,
            level=args.level,
            branch=args.branch,
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            embedding_model=settings.embedding_model,
            result=result,
        )

    payload = asdict(result)
    payload["mlflow_run_id"] = run_id
    print(json.dumps(payload, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
