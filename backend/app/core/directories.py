"""Системные справочники: должности, отделения и ЦМК.

Записи создаются при старте приложения (идемпотентно) и не могут быть удалены.
Полные наименования ЦМК и отделений пока совпадают с краткими — их можно
уточнить через API/UI справочников.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DirectoryDefinition:
    code: str
    name: str


# Код системной должности "Преподаватель": только преподаватели обязаны состоять в ЦМК.
TEACHER_POSITION_CODE = "teacher"

SYSTEM_POSITIONS: tuple[DirectoryDefinition, ...] = (
    DirectoryDefinition(code=TEACHER_POSITION_CODE, name="Преподаватель"),
    DirectoryDefinition(code="deputy_ur", name="Заместитель директора по УР"),
    DirectoryDefinition(code="head_umr", name="Заведующий отделом по УМР"),
    DirectoryDefinition(code="deputy_uvr", name="Заместитель директора по УВР"),
)

SYSTEM_DEPARTMENTS: tuple[DirectoryDefinition, ...] = (
    DirectoryDefinition(code="АИТ", name="АИТ"),
    DirectoryDefinition(code="ДИТ", name="ДИТ"),
    DirectoryDefinition(code="ТПОП", name="ТПОП"),
)

SYSTEM_CMKS: tuple[DirectoryDefinition, ...] = (
    DirectoryDefinition(code="АИТ", name="АИТ"),
    DirectoryDefinition(code="ДИТ", name="ДИТ"),
    DirectoryDefinition(code="ТПОП", name="ТПОП"),
    DirectoryDefinition(code="СЭД", name="СЭД"),
    DirectoryDefinition(code="ТиМД", name="ТиМД"),
    DirectoryDefinition(code="ГД", name="ГД"),
)
