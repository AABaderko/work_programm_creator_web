"""Коды специальностей и назначение отделений."""

from __future__ import annotations

from typing import Annotated

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import Page

SpecialtyCode = Annotated[str, Field(min_length=1, max_length=50)]


class SpecialtyDepartmentCreate(BaseModel):
    """Добавление кода специальности."""

    spec_code: SpecialtyCode
    department_id: UUID4 | None = None

    model_config = ConfigDict(from_attributes=True)


class SpecialtyDepartmentUpdate(BaseModel):
    """Назначение отделения. Явный null сбрасывает отделение."""

    department_id: UUID4 | None = None

    model_config = ConfigDict(from_attributes=True)


class SpecialtyDepartmentRead(BaseModel):
    """Код специальности с отделением и названием из учебного плана."""

    id: UUID4
    spec_code: str
    spec_name: str | None = None
    department_id: UUID4 | None

    model_config = ConfigDict(from_attributes=True)


class SpecialtyDepartmentList(Page[SpecialtyDepartmentRead]):
    """Список кодов специальностей."""

    model_config = ConfigDict(from_attributes=True)
