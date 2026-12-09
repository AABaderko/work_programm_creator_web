"""Проверка текстовых строк рабочей программы."""

from __future__ import annotations

import re

_WHITESPACE_RE = re.compile(r"\s+")


def normalize_row_text(value: str) -> str:
    """Схлопнуть пробелы и убрать пробелы по краям."""
    return _WHITESPACE_RE.sub(" ", value).strip()


def has_letter_edges(value: str) -> bool:
    """Строка начинается и заканчивается буквой; скобки на краях разрешены."""
    text = value.strip()
    if not text:
        return False

    def is_edge_ok(char: str) -> bool:
        return char.isalpha() or char in "()"

    first, last = text[0], text[-1]
    return is_edge_ok(first) and is_edge_ok(last)
