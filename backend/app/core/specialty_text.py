"""Очистка названий профессий и специальностей."""

from __future__ import annotations

import re

_PARENTHESIS_RE = re.compile(r"\s*\([^()]*\)")


def clean_specialty_name(name: str) -> str:
    """Убрать из названия части в скобках и лишние пробелы.

    «Веб-разработка (направленность Разработка веб-приложений)» →
    «Веб-разработка». Вложенные скобки удаляются за несколько проходов.
    """
    value = name.strip()
    previous = None
    while previous != value:
        previous = value
        value = _PARENTHESIS_RE.sub("", value)
    return re.sub(r"\s+", " ", value).strip()
