"""Естественный порядок индексов компетенций."""

from __future__ import annotations

import re

type IndexToken = tuple[int, str | int]

_DIGITS = re.compile(r"\d+")


def competency_index_key(index: str) -> tuple[IndexToken, ...]:
    """Ключ сортировки: «ОК 2» < «ОК 10», «ПК 1.2» < «ПК 1.10»."""
    tokens: list[IndexToken] = []
    position = 0
    for match in _DIGITS.finditer(index):
        prefix = index[position : match.start()]
        if prefix:
            tokens.append((0, prefix.casefold()))
        tokens.append((1, int(match.group())))
        position = match.end()
    suffix = index[position:]
    if suffix:
        tokens.append((0, suffix.casefold()))
    return tuple(tokens)
