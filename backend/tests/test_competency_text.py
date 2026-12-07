"""Тесты нормализации названий компетенций."""

from __future__ import annotations

import pytest
from app.core.competency_text import normalize_competency_name


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Работать с информацией.", "Работать с информацией"),
        ("Работать с информацией;;  ", "Работать с информацией"),
        ("Работать с информацией - ", "Работать с информацией"),
        ("Работать с информацией…", "Работать с информацией"),
        ("Работать с информацией 2", "Работать с информацией"),
        ('Работать с информацией"', "Работать с информацией"),
        ("  Работать с информацией  ", "Работать с информацией"),
        ("...", ""),
    ],
)
def test_normalize_competency_name_strips_trailing_non_letters(raw: str, expected: str) -> None:
    assert normalize_competency_name(raw) == expected
