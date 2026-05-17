#!/usr/bin/env python3
"""Sample 20 chunks from the live Chroma index and synthesize an eval set.

Output schema (data/eval/eval_set.csv):
    question, level, branch, expected_source, expected_page

Each question is the chunk text trimmed to ~120 chars — crude but it gives
us a deterministic ground-truth retrieval target. Refine manually.

Usage:
    python scripts/generate_eval_set.py --level tronc_commun --branch anglais --n 20
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from studybot.config import get_settings  # noqa: E402
from studybot.ingestion.store import ChromaStore, collection_name  # noqa: E402


def _shorten(text: str, n: int = 120) -> str:
    text = " ".join(text.split())
    return text[:n].rstrip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--level", required=True)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", default=str(ROOT / "data" / "eval" / "eval_set.csv"))
    parser.add_argument(
        "--append", action="store_true", help="Append to --out instead of overwriting."
    )
    args = parser.parse_args(argv)

    rng = random.Random(args.seed)
    settings = get_settings()
    store = ChromaStore(settings.chroma_dir)
    col = store.collection(args.level, args.branch)
    name = collection_name(args.level, args.branch)
    raw = col.get(include=["documents", "metadatas"])
    docs = raw.get("documents") or []
    metas = raw.get("metadatas") or []
    if not docs:
        print(f"collection {name!r} is empty — nothing to sample", file=sys.stderr)
        return 2

    pool = list(zip(docs, metas, strict=False))
    rng.shuffle(pool)
    sample = pool[: min(args.n, len(pool))]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if args.append and out_path.is_file() else "w"
    with out_path.open(mode, newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if mode == "w":
            writer.writerow(["question", "level", "branch", "expected_source", "expected_page"])
        for text, meta in sample:
            writer.writerow(
                [
                    _shorten(text),
                    args.level,
                    args.branch,
                    meta.get("source", "unknown"),
                    meta.get("page", "?"),
                ]
            )
    print(f"wrote {len(sample)} rows to {out_path} (mode={mode})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
