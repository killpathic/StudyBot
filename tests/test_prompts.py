"""Phase 4 — prompt templates."""

from __future__ import annotations

from studybot.llm.prompts import format_user_turn, system_prompt
from studybot.retrieval.types import RetrievedChunk


def test_system_prompt_french() -> None:
    p = system_prompt("fr")
    assert "assistant" in p.lower() or "lycéens" in p
    assert "[source:" in p


def test_system_prompt_arabic() -> None:
    p = system_prompt("ar")
    # Arabic word for "student"
    assert "تلاميذ" in p
    assert "[source:" in p


def test_format_user_turn_includes_chunks() -> None:
    chunks = [
        RetrievedChunk(
            id="1",
            text="La mitochondrie produit l'ATP.",
            score=0.9,
            metadata={"source": "svt-2bac.pdf", "page": 12},
        ),
        RetrievedChunk(
            id="2",
            text="La respiration cellulaire …",
            score=0.7,
            metadata={"source": "svt-2bac.pdf", "page": 13},
        ),
    ]
    msg = format_user_turn("Qu'est-ce que la mitochondrie ?", chunks)
    assert "Qu'est-ce que la mitochondrie" in msg
    assert "source=svt-2bac.pdf" in msg
    assert "page=12" in msg
    assert "La mitochondrie produit l'ATP." in msg


def test_format_user_turn_no_chunks() -> None:
    msg = format_user_turn("hello", [])
    assert "aucun extrait" in msg
