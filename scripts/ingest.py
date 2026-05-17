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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest a PDF into the StudyBot index.")
    parser.add_argument("pdf", help="Path to the PDF file.")
    parser.add_argument("--level", required=True, help="e.g. tronc_commun, 1bac, 2bac")
    parser.add_argument("--branch", required=True, help="e.g. sm, pc, svt, lettres, economie")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    settings = get_settings()
    try:
        result = ingest_pdf(args.pdf, level=args.level, branch=args.branch, settings=settings)
    except IngestionError as e:
        print(json.dumps({"error": type(e).__name__, "message": str(e)}), file=sys.stderr)
        return 2

    print(json.dumps(asdict(result), indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
