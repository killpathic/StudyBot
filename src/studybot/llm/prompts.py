"""System and user prompt templates (FR / AR).

The LLM is *instructed* to cite, but the API still returns citations
extracted from the retrieved chunks themselves — never trust LLM citation
strings.
"""

from __future__ import annotations

from typing import Literal

from studybot.retrieval.types import RetrievedChunk

PromptLang = Literal["fr", "ar"]


_SYSTEM_FR = (
    "Tu es un assistant pédagogique pour des lycéens marocains. "
    "Tu réponds STRICTEMENT à partir des extraits de manuels fournis dans le "
    "contexte. Si la réponse n'est pas dans le contexte, dis-le clairement et "
    "refuse de répondre — n'invente jamais. "
    "Après chaque affirmation, cite la source au format "
    "`[source: <nom_fichier>, page N]`. "
    "Réponds dans la langue de la question (français ou arabe)."
)

_SYSTEM_AR = (
    "أنت مساعد تربوي لتلاميذ الثانوي المغاربة. "
    "تجيب فقط انطلاقاً من مقاطع الكتب المدرسية المُقدَّمة في السياق. "
    "إذا لم تكن الإجابة في السياق، قل ذلك بوضوح وارفض الإجابة — لا تخترع أبداً. "
    "بعد كل تصريح، اذكر المصدر بالصيغة `[source: <اسم_الملف>, page N]`. "
    "أجب بنفس لغة السؤال (الفرنسية أو العربية)."
)


def system_prompt(lang: PromptLang) -> str:
    return _SYSTEM_AR if lang == "ar" else _SYSTEM_FR


def format_user_turn(query: str, chunks: list[RetrievedChunk]) -> str:
    """Build the user message: query + numbered context blocks."""
    blocks: list[str] = []
    for i, c in enumerate(chunks, start=1):
        src = c.metadata.get("source", "unknown")
        page = c.metadata.get("page", "?")
        blocks.append(f"[{i}] source={src}, page={page}\n{c.text.strip()}")
    context = "\n\n".join(blocks) if blocks else "(aucun extrait)"
    return f"Question:\n{query}\n\nContexte:\n{context}"
