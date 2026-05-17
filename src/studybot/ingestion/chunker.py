"""Token-window chunker.

Uses the embedder's tokenizer for accurate counts. Falls back to whitespace
splitting if no tokenizer is supplied — useful in tests.

Note: the default chunk_size (500) exceeds the chosen embedder's
max_seq_length (128 for `paraphrase-multilingual-MiniLM-L12-v2`). The
embedder will silently truncate. We log a one-time WARNING when this happens
and leave it to a later phase to either lower the chunk size or pick a
longer-context model — both decisions need eval data we don't have yet.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Protocol

from langdetect import LangDetectException, detect

from studybot.ingestion.document import Chunk, Document

logger = logging.getLogger(__name__)


class _Tokenizer(Protocol):
    def tokenize(self, text: str) -> list[int]: ...
    def detokenize(self, token_ids: list[int]) -> str: ...
    @property
    def max_seq_length(self) -> int: ...


def _detect_lang(text: str) -> str:
    try:
        lang = detect(text)
    except LangDetectException:
        return "und"
    if lang.startswith("ar"):
        return "ar"
    if lang == "fr":
        return "fr"
    return lang or "und"


def _chunk_id(source: str, page: int, level: str, branch: str, text: str) -> str:
    h = hashlib.sha256()
    h.update(f"{source}|{page}|{level}|{branch}|".encode())
    h.update(text.encode("utf-8"))
    return h.hexdigest()


def _whitespace_token_windows(text: str, size: int, overlap: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    step = max(1, size - overlap)
    windows: list[str] = []
    for start in range(0, len(words), step):
        window = words[start : start + size]
        if not window:
            break
        windows.append(" ".join(window))
        if start + size >= len(words):
            break
    return windows


def _model_token_windows(text: str, tokenizer: _Tokenizer, size: int, overlap: int) -> list[str]:
    ids = tokenizer.tokenize(text)
    if not ids:
        return []
    step = max(1, size - overlap)
    out: list[str] = []
    for start in range(0, len(ids), step):
        window = ids[start : start + size]
        if not window:
            break
        out.append(tokenizer.detokenize(window))
        if start + size >= len(ids):
            break
    return out


_WARNED_ABOUT_SEQ = False


def chunk_documents(
    docs: list[Document],
    *,
    level: str,
    branch: str,
    chunk_size: int = 500,
    overlap: int = 50,
    tokenizer: _Tokenizer | None = None,
    doc_type: str = "lesson",
) -> list[Chunk]:
    """Split per-page Documents into overlapping windows; attach metadata.

    `doc_type` is propagated to each chunk's metadata for later filtering
    (e.g. eval slices restricted to exam material). Allowed values are
    convention: lesson | exam | exercice | mixed. We do NOT enforce here.
    """
    global _WARNED_ABOUT_SEQ
    if tokenizer is not None and chunk_size > tokenizer.max_seq_length and not _WARNED_ABOUT_SEQ:
        logger.warning(
            "chunk_size=%d exceeds embedder max_seq_length=%d — text will be truncated "
            "during embedding. See chunker.py docstring.",
            chunk_size,
            tokenizer.max_seq_length,
        )
        _WARNED_ABOUT_SEQ = True

    chunks: list[Chunk] = []
    for doc in docs:
        if not doc.text.strip():
            continue
        windows = (
            _model_token_windows(doc.text, tokenizer, chunk_size, overlap)
            if tokenizer is not None
            else _whitespace_token_windows(doc.text, chunk_size, overlap)
        )
        for w in windows:
            if not w.strip():
                continue
            lang = _detect_lang(w)
            cid = _chunk_id(doc.source, doc.page, level, branch, w)
            chunks.append(
                Chunk(
                    id=cid,
                    text=w,
                    metadata={
                        "source": doc.source,
                        "page": doc.page,
                        "level": level,
                        "branch": branch,
                        "lang": lang,
                        "type": doc_type,
                    },
                )
            )
    return chunks
