"""Phase 6 — eval harness math + CSV loader."""

from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _import_evaluate():  # type: ignore[no-untyped-def]
    if "evaluate_script" in sys.modules:
        return sys.modules["evaluate_script"]
    spec = importlib.util.spec_from_file_location(
        "evaluate_script", REPO_ROOT / "scripts" / "evaluate.py"
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    # Register BEFORE exec_module so dataclass(slots=True) can find it.
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class _FakeRetriever:
    """Returns hits in a fixed order so the math is deterministic."""

    def __init__(self, table: dict[str, list[tuple[str, int]]]) -> None:
        self.table = table

    def retrieve(self, query: str, *, level: str, branch: str, k: int):  # type: ignore[no-untyped-def]
        from studybot.retrieval.types import RetrievedChunk

        out = []
        for src, page in self.table.get(query, []):
            out.append(
                RetrievedChunk(
                    id=f"{src}-{page}",
                    text="...",
                    score=0.9,
                    metadata={"source": src, "page": page},
                )
            )
        return out[:k]


def _csv_path(tmp_path: Path, rows: list[tuple]) -> Path:
    p = tmp_path / "eval.csv"
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["question", "level", "branch", "expected_source", "expected_page"])
        for r in rows:
            w.writerow(r)
    return p


def test_eval_perfect_score(tmp_path: Path) -> None:
    ev = _import_evaluate()
    p = _csv_path(
        tmp_path,
        [
            ("q1", "2bac", "svt", "a.pdf", "1"),
            ("q2", "2bac", "svt", "b.pdf", "2"),
        ],
    )
    rows = ev._load_rows(p)
    retr = _FakeRetriever(
        {
            "q1": [("a.pdf", 1), ("z.pdf", 9)],
            "q2": [("b.pdf", 2), ("y.pdf", 9)],
        }
    )
    res = ev.evaluate(rows, retr, k=5)
    assert res.rows == 2
    assert res.recall_at_1 == 1.0
    assert res.recall_at_k == 1.0
    assert res.mrr == 1.0


def test_eval_partial_score(tmp_path: Path) -> None:
    ev = _import_evaluate()
    p = _csv_path(
        tmp_path,
        [
            ("q1", "2bac", "svt", "a.pdf", "1"),
            ("q2", "2bac", "svt", "b.pdf", "2"),
        ],
    )
    rows = ev._load_rows(p)
    retr = _FakeRetriever(
        {
            "q1": [("z.pdf", 9), ("a.pdf", 1)],  # rank 2
            "q2": [("y.pdf", 9), ("x.pdf", 8)],  # miss
        }
    )
    res = ev.evaluate(rows, retr, k=5)
    assert res.recall_at_1 == 0.0
    assert res.recall_at_k == 0.5
    assert res.mrr == pytest.approx(0.25)  # (1/2 + 0) / 2


def test_eval_no_hits(tmp_path: Path) -> None:
    ev = _import_evaluate()
    p = _csv_path(tmp_path, [("q", "L", "B", "wanted.pdf", "1")])
    rows = ev._load_rows(p)
    retr = _FakeRetriever({"q": [("other.pdf", 1)]})
    res = ev.evaluate(rows, retr, k=5)
    assert res.recall_at_1 == 0.0
    assert res.recall_at_k == 0.0
    assert res.mrr == 0.0


def test_eval_missing_file_raises(tmp_path: Path) -> None:
    ev = _import_evaluate()
    with pytest.raises(FileNotFoundError):
        ev._load_rows(tmp_path / "nope.csv")


# Silence "unused" lint for stdlib bits used only inside helpers.
_ = sys
