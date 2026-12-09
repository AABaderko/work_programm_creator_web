"""Библиографическое описание источников по ГОСТ Р 7.0.100-2018.

Модуль ничего не знает о БД и HTTP: на входе объект записи с полями
областей описания, на выходе — готовая строка ссылки и порядок
расположения источников в списке литературы.
"""

from __future__ import annotations

from datetime import date
from typing import Any

PUBLICATION_KIND_BOOK = "book"
PUBLICATION_KIND_ARTICLE = "article"
PUBLICATION_KIND_ELECTRONIC = "electronic"
PUBLICATION_KIND_NORMATIVE = "normative"
PUBLICATION_KINDS = (
    PUBLICATION_KIND_BOOK,
    PUBLICATION_KIND_ARTICLE,
    PUBLICATION_KIND_ELECTRONIC,
    PUBLICATION_KIND_NORMATIVE,
)

PUBLICATION_LANGUAGE_RU = "ru"
PUBLICATION_LANGUAGE_FOREIGN = "foreign"
PUBLICATION_LANGUAGES = (PUBLICATION_LANGUAGE_RU, PUBLICATION_LANGUAGE_FOREIGN)

KIND_LABELS = {
    PUBLICATION_KIND_BOOK: "Книга (печатная)",
    PUBLICATION_KIND_ARTICLE: "Статья",
    PUBLICATION_KIND_ELECTRONIC: "Электронный ресурс",
    PUBLICATION_KIND_NORMATIVE: "Нормативный документ",
}

LANGUAGE_LABELS = {
    PUBLICATION_LANGUAGE_RU: "Отечественный",
    PUBLICATION_LANGUAGE_FOREIGN: "Зарубежный",
}

# Порядок разделов списка литературы:
# нормативные документы → отечественные → зарубежные → интернет-ресурсы.
_ORDER_NORMATIVE = 0
_ORDER_DOMESTIC = 1
_ORDER_FOREIGN = 2
_ORDER_INTERNET = 3


def publication_order_group(kind: str, language: str) -> int:
    """Номер раздела списка литературы для источника."""
    if kind == PUBLICATION_KIND_NORMATIVE:
        return _ORDER_NORMATIVE
    if kind == PUBLICATION_KIND_ELECTRONIC:
        return _ORDER_INTERNET
    if language == PUBLICATION_LANGUAGE_FOREIGN:
        return _ORDER_FOREIGN
    return _ORDER_DOMESTIC


def sort_publications(items: list[Any]) -> list[Any]:
    """Отсортировать источники: по разделам, внутри раздела — по описанию."""
    return sorted(
        items,
        key=lambda item: (
            publication_order_group(getattr(item, "kind", ""), getattr(item, "language", "")),
            build_reference(item).casefold(),
        ),
    )


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _append_area(result: str, segment: str) -> str:
    """Соединить области описания: «. — », без удвоения точки."""
    if result.endswith("."):
        return f"{result} — {segment}"
    return f"{result}. — {segment}"


def _year(value: object) -> int | None:
    return value if isinstance(value, int) else None


def _access_date(value: object) -> date | None:
    return value if isinstance(value, date) else None


def build_reference(item: Any, access_date: Any = None) -> str:
    """Собрать библиографическое описание из полей записи.

    Области соединяются «. — », элементы внутри области — « : », « / ».
    Для электронных ресурсов обязателен блок «Текст : электронный» и URL;
    дата обращения передаётся отдельно — она задаётся внутри рабочей
    программы, а не в общем справочнике.
    """
    kind = _text(getattr(item, "kind", "")) or PUBLICATION_KIND_BOOK
    authors = _text(getattr(item, "authors", ""))
    title = _text(getattr(item, "title", ""))
    title_info = _text(getattr(item, "title_info", ""))
    responsibility = _text(getattr(item, "responsibility", ""))
    edition_info = _text(getattr(item, "edition_info", ""))
    place = _text(getattr(item, "place", ""))
    publisher = _text(getattr(item, "publisher", ""))
    year = _year(getattr(item, "year", None))
    pages = _text(getattr(item, "pages", ""))
    physical_info = _text(getattr(item, "physical_info", ""))
    series = _text(getattr(item, "series", ""))
    series_issn = _text(getattr(item, "series_issn", ""))
    notes = _text(getattr(item, "notes", ""))
    isbn = _text(getattr(item, "isbn", ""))
    container_title = _text(getattr(item, "container_title", ""))
    issue = _text(getattr(item, "issue", ""))
    url = _text(getattr(item, "url", ""))
    access_date = _access_date(access_date)

    head = title
    if title_info:
        head += f" : {title_info}"
    if responsibility:
        head += f" / {responsibility}"
    if authors:
        head = f"{authors} {head}" if authors.endswith(".") else f"{authors}. {head}"

    segments: list[str] = [head] if head else []

    if kind == PUBLICATION_KIND_ARTICLE:
        if container_title:
            segments[-1] = f"{segments[-1]} // {container_title}" if segments else container_title
        if year is not None:
            segments.append(str(year))
        if issue:
            segments.append(f"№ {issue}")
        if pages:
            segments.append(f"С. {pages}")
    else:
        if edition_info:
            segments.append(edition_info)
        publication_place = " : ".join(part for part in (place, publisher) if part)
        if publication_place and year is not None:
            publication_place += f", {year}"
        elif year is not None:
            publication_place = str(year)
        if publication_place:
            segments.append(publication_place)
        physical = f"{pages} с." if pages else ""
        if physical_info:
            physical = f"{physical} : {physical_info}" if physical else physical_info
        if physical:
            segments.append(physical)
        if series:
            series_part = f"({series}"
            if series_issn:
                series_part += f" : ISSN {series_issn}"
            series_part += ")"
            segments.append(series_part)
        if isbn:
            segments.append(f"ISBN {isbn}")

    if notes:
        segments.append(notes)

    if kind == PUBLICATION_KIND_ELECTRONIC:
        segments.append("Текст : электронный")
        if url:
            access = f"URL: {url}"
            if access_date is not None:
                access += f" (дата обращения: {access_date.strftime('%d.%m.%Y')})"
            segments.append(access)
    else:
        segments.append("Текст : непосредственный")

    result = segments[0] if segments else ""
    for segment in segments[1:]:
        result = _append_area(result, segment)
    return result
