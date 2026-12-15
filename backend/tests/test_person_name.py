"""Тесты разбора и форматирования ФИО."""

from __future__ import annotations

import pytest
from app.core.person_name import doc_name, full_name, short_name, split_full_name


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Иванов Иван Иванович", ("Иванов", "Иван", "Иванович")),
        ("Иванов Иван", ("Иванов", "Иван", None)),
        ("Иванов", ("Иванов", None, None)),
        ("  Иванов   Иван  Иванович ", ("Иванов", "Иван", "Иванович")),
        ("", (None, None, None)),
        (None, (None, None, None)),
        ("   ", (None, None, None)),
    ],
)
def test_split_full_name(
    raw: str | None, expected: tuple[str | None, str | None, str | None]
) -> None:
    assert split_full_name(raw) == expected


def test_full_name_formats() -> None:
    assert full_name("Петров", "Пётр", "Петрович") == "Петров Пётр Петрович"
    assert full_name("Петров", "Пётр", None) == "Петров Пётр"


def test_short_name_formats() -> None:
    # Краткая запись для интерфейса: «Фамилия И.О.».
    assert short_name("Петров", "Пётр", "Петрович") == "Петров П.П."
    assert short_name("Петров", "Пётр", None) == "Петров П."
    assert short_name("Петров", None, None) == "Петров"


def test_doc_name_formats() -> None:
    # Формат рабочей программы: «И.О. Фамилия».
    assert doc_name("Петров", "Пётр", "Петрович") == "П.П. Петров"
    assert doc_name("Петров", "Пётр", None) == "П. Петров"
    assert doc_name("Петров", None, None) == "Петров"


def test_short_name_keeps_last_name_case() -> None:
    assert short_name("санников", "пётр", None) == "санников П."
    assert doc_name("санников", "пётр", "петрович") == "П.П. санников"


def test_short_name_keeps_existing_initials() -> None:
    # Имя из учебного плана уже содержит инициалы («Рогова Д.Б.») — сохраняем их.
    assert short_name("Рогова", "Д.Б.", None) == "Рогова Д.Б."
    assert doc_name("Рогова", "Д.Б.", None) == "Д.Б. Рогова"
    assert full_name("Рогова", "Д.Б.", None) == "Рогова Д.Б."
