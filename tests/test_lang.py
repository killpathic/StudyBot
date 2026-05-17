"""Phase 3 — language detection wrapper."""

from __future__ import annotations

from studybot.routing.lang import detect_language


def test_french_sample() -> None:
    assert (
        detect_language(
            "Bonjour, expliquez-moi le rôle de la mitochondrie dans la respiration cellulaire."
        )
        == "fr"
    )


def test_arabic_sample() -> None:
    assert detect_language("اشرح لي وظيفة الميتوكوندريا في التنفس الخلوي.") == "ar"


def test_english_sample() -> None:
    assert (
        detect_language("Hello, please explain the role of the mitochondria in respiration.")
        == "other"
    )


def test_empty_and_short() -> None:
    assert detect_language("") == "other"
    assert detect_language("   ") == "other"
    assert detect_language("a") == "other"
