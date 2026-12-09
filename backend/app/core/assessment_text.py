"""Разбор и очистка строк раздела «Контроль и оценка».

ИИ и документы часто пишут весь перечень одной ячейкой: с шапкой таблицы
(«Перечень умений, осваиваемых в рамках дисциплины:»), нумерацией и
разделителями «;», «.», «,», «:», буллетами. Эти функции делят такой текст
на отдельные ячейки и убирают приписки и висячие знаки препинания.
"""

from __future__ import annotations

import re

# Шапки вида «Перечень умений, осваиваемых в рамках дисциплины:».
_HEADER_RE = re.compile(r"^\s*перечень\s+[^:;]{0,80}[:;]?\s*", re.IGNORECASE)
# Нумерация в начале строки: «1)», «2.», «3,».
_NUMBERING_RE = re.compile(r"^\s*\d+[.)),]\s*")
# Висячие знаки по краям ячейки (кавычки-ёлочки не трогаем: они часть данных).
_EDGE_CHARS = " \t:;,.–—-*•·\"'()"

# Заголовки столбцов, попавшие в ячейку целиком, не являются данными.
_COLUMN_HEADERS = {
    "результаты обучения",
    "критерии оценки",
    "методы оценки",
}


def _strip_edges(text: str) -> str:
    return text.strip(_EDGE_CHARS).strip()


def clean_assessment_item(text: str) -> str:
    """Очистить текст одной ячейки: без шапок, нумерации и висячих знаков."""
    result = _strip_edges(_HEADER_RE.sub("", _strip_edges(text)))
    for _ in range(3):
        stripped = _HEADER_RE.sub("", result, count=1)
        if stripped == result:
            break
        result = _strip_edges(stripped)
    result = _NUMBERING_RE.sub("", result)
    result = re.sub(r"\s+", " ", result)
    return _strip_edges(result)


def _strip_header_prefix(text: str) -> str:
    """Срезать шапки «Перечень умений/знаний...:» до разбиения на пункты."""
    result = _strip_edges(text)
    for _ in range(3):
        stripped = _HEADER_RE.sub("", result, count=1)
        if stripped == result:
            break
        result = _strip_edges(stripped)
    return result


def _split_block(block: str) -> list[str]:
    """Разделить блок на пункты по знакам-перечислителям.

    Разделители: «;», «.», «:» и буллеты. Запятая разделителем не является —
    она часть формулировок пунктов. Точка не разделяет десятичные числа
    («2.5»), тире внутри формулировок тоже не разделитель.
    """
    parts = [_NUMBERING_RE.sub("", part) for part in re.split(r"\s*[;•▪◦]\s*", block)]
    result: list[str] = []
    for part in parts:
        for piece in re.split(r"(?<!\d)\.(?!\d)|:\s*", part):
            result.append(piece)
    return result


def split_assessment_items(text: str) -> list[str]:
    """Разделить ячейку на логические пункты.

    Разделители: перенос строки, «;», «.», «:» и буллеты. Запятая и тире
    внутри формулировок разделителями не считаются.
    """
    if not text:
        return []
    items: list[str] = []
    seen: set[str] = set()
    for block in text.replace("\r\n", "\n").split("\n"):
        for part in _split_block(_strip_header_prefix(block)):
            cleaned = clean_assessment_item(part)
            if not cleaned or cleaned.lower() in _COLUMN_HEADERS:
                continue
            key = cleaned.lower()
            if key in seen:
                continue
            seen.add(key)
            items.append(cleaned)
    return items[:30]
