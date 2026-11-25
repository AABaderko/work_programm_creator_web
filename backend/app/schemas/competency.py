"""Компетенции учебного плана."""

from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import Page


class CompetencyCreate(BaseModel):
    plan_id: UUID4
    code: str = Field(min_length=1, max_length=50)
    index: str = Field(max_length=50)
    name: str = Field(min_length=1, max_length=1000)

    model_config = ConfigDict(from_attributes=True)


class CompetencyUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=50)
    index: str | None = Field(default=None, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=1000)

    model_config = ConfigDict(from_attributes=True)


class CompetencyRead(BaseModel):
    id: UUID4
    plan_id: UUID4
    code: str
    index: str
    name: str

    model_config = ConfigDict(from_attributes=True)


class CompetencyList(Page[CompetencyRead]):
    model_config = ConfigDict(from_attributes=True)
