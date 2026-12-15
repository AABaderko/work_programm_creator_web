"""Разбор и форматирование ФИО пользователей.

Три формата записи (см. ADR о разделении ФИО):
- полное: «Фамилия Имя Отчество» — значение `full_name`;
- краткое (UI): «Фамилия И.О.» — значение `short_name`;
- для рабочей программы: «И.О. Фамилия» — значение `doc_name`.

Имя и отчество необязательны: без отчества — «Фамилия И.» / «И. Фамилия»,
без имени — просто «Фамилия». Данные из учебного плана могут содержать
уже готовые инициалы («Д.Б.») — они сохраняются как есть.
"""

from __future__ import annotations

import re

_LAST = 0
_FIRST = 1
_PATRONYMIC = 2

_INITIALS_PATTERN = re.compile(r"(?:[A-Za-zА-Яа-яЁё]\.\s*)+")


def split_full_name(value: str | None) -> tuple[str | None, str | None, str | None]:
    """Разобрать строку «Фамилия Имя Отчество» на части.

    Первое слово считается фамилией, второе — именем, остальные — отчеством.
    Строка из одного слова целиком считается фамилией.
    """
    if not value or not value.strip():
        return None, None, None
    parts = value.split()
    last = parts[_LAST]
    first = parts[_FIRST] if len(parts) > _FIRST else None
    patronymic = " ".join(parts[_PATRONYMIC:]) if len(parts) > _PATRONYMIC else None
    return last, first, patronymic


def _initials(values: tuple[str | None, ...]) -> str:
    """Инициалы: «И.О.» из имени и отчества; готовые инициалы сохраняются."""
    result: list[str] = []
    for value in values:
        if not value or not value.strip():
            continue
        token = value.strip()
        if _INITIALS_PATTERN.fullmatch(token):
            result.extend(re.findall(r"[A-Za-zА-Яа-яЁё]\.", token))
        else:
            result.append(f"{token[0].upper()}.")
    return "".join(result)


def full_name(last_name: str | None, first_name: str | None, patronymic: str | None) -> str:
    """Полная запись: «Фамилия Имя Отчество»."""
    return " ".join(part for part in (last_name, first_name, patronymic) if part)


def short_name(last_name: str | None, first_name: str | None, patronymic: str | None) -> str:
    """Краткая запись для интерфейса: «Фамилия И.О.»."""
    initials = _initials((first_name, patronymic))
    if not initials:
        return last_name or ""
    return f"{last_name} {initials}"


def doc_name(last_name: str | None, first_name: str | None, patronymic: str | None) -> str:
    """Запись для рабочей программы: «И.О. Фамилия»."""
    initials = _initials((first_name, patronymic))
    if not initials:
        return last_name or ""
    return f"{initials} {last_name}"
