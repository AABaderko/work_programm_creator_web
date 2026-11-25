"""Разделы учебного плана и постоянный справочник разделов."""

from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import Page


class BaseSectionCreate(BaseModel):
    """Создание базового раздела (id — код из файла)."""

    id: int = Field(ge=1, le=100000)
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=20)
    parent_id: int | None = None

    model_config = ConfigDict(from_attributes=True)


class BaseSectionUpdate(BaseModel):
    """Редактирование базового раздела."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    code: str | None = Field(default=None, min_length=1, max_length=20)
    parent_id: int | None = None

    model_config = ConfigDict(from_attributes=True)


class BaseSectionRead(BaseModel):
    """Базовый раздел (постоянный справочник)."""

    id: int
    name: str
    code: str
    parent_id: int | None

    model_config = ConfigDict(from_attributes=True)


class BaseSectionList(Page[BaseSectionRead]):
    model_config = ConfigDict(from_attributes=True)


class PlanSectionCreate(BaseModel):
    """Создание раздела учебного плана."""

    plan_id: UUID4
    number: int = Field(ge=1, le=100000)
    name: str = Field(min_length=1, max_length=300)
    code: str = Field(max_length=20)
    group_code: int | None = None

    model_config = ConfigDict(from_attributes=True)


class PlanSectionUpdate(BaseModel):
    """Редактирование раздела учебного плана."""

    number: int | None = Field(default=None, ge=1, le=100000)
    name: str | None = Field(default=None, min_length=1, max_length=300)
    code: str | None = Field(default=None, max_length=20)
    group_code: int | None = None

    model_config = ConfigDict(from_attributes=True)


class PlanSectionRead(BaseModel):
    """Раздел учебного плана."""

    id: UUID4
    plan_id: UUID4
    number: int
    name: str
    code: str
    group_code: int | None

    model_config = ConfigDict(from_attributes=True)


class PlanSectionList(Page[PlanSectionRead]):
    model_config = ConfigDict(from_attributes=True)
