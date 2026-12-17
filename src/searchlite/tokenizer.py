"""Tokenization helpers for Searchlite."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


def normalize_text(text: str) -> str:
    """Lower-case and strip accents from text."""
    if text is None:
        return ""
    text = str(text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower()


def tokenize(text: str, *, min_len: int = 2, stop_words: set[str] | None = None) -> list[str]:
    """Split text into normalized tokens."""
    normalized = normalize_text(text)
    tokens = _TOKEN_RE.findall(normalized)
    if stop_words is None:
        stop_words = _DEFAULT_STOP_WORDS
    out: list[str] = []
    for token in tokens:
        if len(token) < min_len:
            continue
        if token in stop_words:
            continue
        out.append(token)
    return out


def tokenize_with_positions(text: str, *, min_len: int = 2, stop_words: set[str] | None = None) -> list[tuple[str, int]]:
    """Return tokens with their character offsets in the normalized text."""
    normalized = normalize_text(text)
    out: list[tuple[str, int]] = []
    if stop_words is None:
        stop_words = _DEFAULT_STOP_WORDS
    for match in _TOKEN_RE.finditer(normalized):
        token = match.group(0)
        if len(token) < min_len or token in stop_words:
            continue
        out.append((token, match.start()))
    return out


_DEFAULT_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "to", "was", "were", "with",
}