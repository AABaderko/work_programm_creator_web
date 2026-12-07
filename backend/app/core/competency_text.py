"""Нормализация текстовых данных компетенций."""

from __future__ import annotations


def normalize_competency_name(name: str) -> str:
    """Убрать с конца названия компетенции все символы, кроме букв.

    Точки, запятые, точки с запятой, тире, кавычки, цифры и пробелы в конце
    удаляются до последней буквы: «Работать с информацией.;» →
    «Работать с информацией».
    """
    value = name.strip()
    end = len(value)
    while end > 0 and not value[end - 1].isalpha():
        end -= 1
    return value[:end]
