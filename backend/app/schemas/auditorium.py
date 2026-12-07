"""Группы и аудитории учебного плана."""

from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import Page


class AuditoriumGroupCreate(BaseModel):
    plan_id: UUID4
    name: str = Field(min_length=1, max_length=300)
    model_config = ConfigDict(from_attributes=True)


class AuditoriumGroupUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=300)
    model_config = ConfigDict(from_attributes=True)


class AuditoriumGroupRead(BaseModel):
    id: UUID4
    plan_id: UUID4
    name: str
    position: int
    model_config = ConfigDict(from_attributes=True)


class AuditoriumGroupList(Page[AuditoriumGroupRead]):
    model_config = ConfigDict(from_attributes=True)


class AuditoriumCreate(BaseModel):
    plan_id: UUID4
    group_id: UUID4
    name: str = Field(min_length=1, max_length=300)
    model_config = ConfigDict(from_attributes=True)


class AuditoriumUpdate(BaseModel):
    group_id: UUID4 | None = None
    name: str | None = Field(default=None, min_length=1, max_length=300)
    model_config = ConfigDict(from_attributes=True)


class AuditoriumRead(BaseModel):
    id: UUID4
    plan_id: UUID4
    group_id: UUID4 | None
    num_order: int
    name: str
    position: int
    model_config = ConfigDict(from_attributes=True)


class AuditoriumList(Page[AuditoriumRead]):
    model_config = ConfigDict(from_attributes=True)
