"""Практики, их семестры и связи с компетенциями."""

from __future__ import annotations

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import Page


class PracticeCreate(BaseModel):
    plan_id: UUID4
    section_id: UUID4 | None = None
    index: str | None = Field(default=None, max_length=50)
    name: str = Field(min_length=1, max_length=500)
    total_hours: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(from_attributes=True)


class PracticeUpdate(BaseModel):
    section_id: UUID4 | None = None
    index: str | None = Field(default=None, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=500)
    total_hours: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(from_attributes=True)


class PracticeRead(BaseModel):
    id: UUID4
    plan_id: UUID4
    section_id: UUID4 | None
    index: str | None
    name: str
    total_hours: int | None

    model_config = ConfigDict(from_attributes=True)


class PracticeList(Page[PracticeRead]):
    model_config = ConfigDict(from_attributes=True)


class PracticeSemesterCreate(BaseModel):
    practice_id: UUID4
    number: int = Field(ge=1, le=100)
    hours: int | None = Field(default=None, ge=0)
    weeks: int | None = Field(default=None, ge=0)
    cwe: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(from_attributes=True)


class PracticeSemesterUpdate(BaseModel):
    number: int | None = Field(default=None, ge=1, le=100)
    hours: int | None = Field(default=None, ge=0)
    weeks: int | None = Field(default=None, ge=0)
    cwe: int | None = Field(default=None, ge=0)

    model_config = ConfigDict(from_attributes=True)


class PracticeSemesterRead(BaseModel):
    id: UUID4
    practice_id: UUID4
    number: int
    hours: int | None
    weeks: int | None
    cwe: int | None

    model_config = ConfigDict(from_attributes=True)


class PracticeSemesterList(Page[PracticeSemesterRead]):
    model_config = ConfigDict(from_attributes=True)


class PracticeCompetencyCreate(BaseModel):
    practice_id: UUID4
    competency_id: UUID4

    model_config = ConfigDict(from_attributes=True)


class PracticeCompetencyUpdate(BaseModel):
    competency_id: UUID4 | None = None

    model_config = ConfigDict(from_attributes=True)


class PracticeCompetencyRead(BaseModel):
    id: UUID4
    practice_id: UUID4
    competency_id: UUID4

    model_config = ConfigDict(from_attributes=True)


class PracticeCompetencyList(Page[PracticeCompetencyRead]):
    model_config = ConfigDict(from_attributes=True)
