"""Проверка текстовых строк рабочей программы."""

from __future__ import annotations

import re

_WHITESPACE_RE = re.compile(r"\s+")


def normalize_row_text(value: str) -> str:
    """Схлопнуть пробелы и убрать пробелы по краям."""
    return _WHITESPACE_RE.sub(" ", value).strip()


def has_letter_edges(value: str) -> bool:
    """Строка начинается и заканчивается буквой."""
    text = value.strip()
    return bool(text) and text[0].isalpha() and text[-1].isalpha()
