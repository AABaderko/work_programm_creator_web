"""Нормализация авторов источников: единый формат «Фамилия И.О.».

ИИ извлекает авторов из литературы в произвольном виде: «И.О. Фамилия»,
«Фамилия Имя Отчество», «Фамилия И. О.» и т.п. Для справочника источников
нужен один канонический формат — «Фамилия И.О.» — независимо от записи
в файле. Автор без инициалов (например, организация или аббревиатура
«ФГОС СПО») сохраняется как есть.
"""

from __future__ import annotations

import re

# Один инициал: буква с точкой; подряд — один или два («И.О.»).
_INITIALS = r"(?:[A-Za-zА-Яа-яЁё]\.\s?)+"
_INITIALS_TOKEN = re.compile(rf"^{_INITIALS}$")
_INITIAL_LETTER = re.compile(r"([A-Za-zА-Яа-яЁё])\.")
# Фамилия: слово без точки на конце.
_SURNAME = r"[A-Za-zА-Яа-яЁё][A-Za-zА-Яа-яЁё'’-]*"

_LEADING_INITIALS = re.compile(rf"^({_INITIALS})\s*({_SURNAME})$")
_TRAILING_INITIALS = re.compile(rf"^({_SURNAME})\s+({_INITIALS})$")
# Полная запись: «Фамилия Имя [Отчество]» — все слова без точек.
_FULL_NAME = re.compile(rf"^({_SURNAME})\s+({_SURNAME})(?:\s+({_SURNAME}))?$")

# Разделитель списка авторов: запятая и точка с запятой.
_SPLIT = re.compile(r"[;,]\s*")
# Библиографическое «и др.» (перечислены не все авторы): отрезается,
# чтобы остался канонический список «Фамилия И.О.».
_ET_AL = re.compile(r"\s+и\s+др\.?\s*$", re.IGNORECASE)


def _is_person_word(word: str) -> bool:
    """Имя/отчество, а не аббревиатура: первая буква заглавная, остальные есть строчные."""
    stripped = word.strip(".")
    return bool(stripped) and stripped[0].isupper() and any(char.islower() for char in stripped[1:])


def _initials(given: str) -> str:
    """«И. О.» / «И.О.» / «Иван Отчество» → «И.О.»: инициалы слитно."""
    result: list[str] = []
    for token in given.split():
        if _INITIALS_TOKEN.match(token):
            result.extend(f"{letter}." for letter in _INITIAL_LETTER.findall(token))
        else:
            word = token.strip(".")
            if word:
                result.append(f"{word[0].upper()}.")
    return "".join(result)


def _normalize_author(token: str) -> str:
    """Одного автора привести к «Фамилия И.О.» или вернуть как есть."""
    text = " ".join(token.replace("\u00a0", " ").split()).strip(",; ")
    if not text:
        return ""
    match = _LEADING_INITIALS.match(text)
    if match is not None:
        return f"{match.group(2)} {_initials(match.group(1))}"
    match = _TRAILING_INITIALS.match(text)
    if match is not None:
        return f"{match.group(1)} {_initials(match.group(2))}"
    match = _FULL_NAME.match(text)
    if match is not None:
        # «Фамилия Имя [Отчество]» — инициалы из последующих слов. Слова-аббревиатуры
        # («ФГОС СПО») инициалами не считаем: это не имя человека.
        given = " ".join(part for part in match.groups()[1:] if part)
        words = given.split()
        if words and all(_is_person_word(word) for word in words):
            return f"{match.group(1)} {_initials(given)}"
    return text


def _looks_like_author_with_initials(token: str) -> bool:
    return bool(_LEADING_INITIALS.match(token) or _TRAILING_INITIALS.match(token))


def _split_authors(value: str) -> list[str]:
    """Разделить строку на авторов: запятые, точки с запятой, союз «и»."""
    tokens = [token for token in _SPLIT.split(value) if token and token.strip()]
    result: list[str] = []
    for token in tokens:
        # Библиографическое «и др.» (перечислены не все авторы) отрезается.
        token = _ET_AL.sub("", token)
        if not token.strip():
            continue
        # «Иванов И.И. и Петров П.П.» — два автора; «Фонд развития и науки»
        # без инициалов не делится.
        parts = re.split(r"\s+и\s+", token.strip()) if " и " in token else [token]
        if len(parts) > 1 and all(_looks_like_author_with_initials(p) for p in parts):
            result.extend(parts)
        else:
            result.append(token)
    return result


def normalize_authors(value: str | None) -> str:
    """Список авторов источника в формате «Фамилия И.О.» через запятую.

    Каждого автора из записи в файле («И.О. Фамилия», «Фамилия Имя
    Отчество», «Фамилия И. О.») приводим к «Фамилия И.О.». Нераспознанные
    фрагменты (организации, сокращения) сохраняются без изменений.
    """
    if not value:
        return ""
    authors = [_normalize_author(token) for token in _split_authors(value)]
    return ", ".join(author for author in authors if author)
