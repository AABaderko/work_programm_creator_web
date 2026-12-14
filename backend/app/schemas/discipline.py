"""Дисциплины, семестры, аттестации и связи с компетенциями."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field, computed_field

from app.core.plan_constants import CONTROL_TYPES
from app.schemas.common import Page

Hour = Annotated[int | None, Field(ge=0)]


class _DisciplineHours(BaseModel):
    total_hours: Hour = None
    self_study_hours: Hour = None
    consultation_hours: Hour = None
    mandatory_hours: Hour = None
    theory_hours: Hour = None
    practice_hours: Hour = None
    lab_hours: Hour = None
    seminar_hours: Hour = None
    individual_hours: Hour = None
    group_hours: Hour = None
    course_project_hours: Hour = None
    attestation_hours: Hour = None
    project_hours: Hour = None
    variative_hours: Hour = None

    model_config = ConfigDict(from_attributes=True)


class _SemesterHours(BaseModel):
    self_study_hours: Hour = None
    consultation_hours: Hour = None
    total_hours: Hour = None
    lecture_hours: Hour = None
    practice_hours: Hour = None
    lab_hours: Hour = None
    seminar_hours: Hour = None
    individual_hours: Hour = None
    group_hours: Hour = None
    course_project_hours: Hour = None
    attestation_hours: Hour = None
    project_hours: Hour = None

    model_config = ConfigDict(from_attributes=True)


class DisciplineCreate(_DisciplineHours):
    plan_id: UUID4
    section_id: UUID4 | None = None
    index: str | None = Field(default=None, max_length=50)
    name: str = Field(min_length=1, max_length=500)


class DisciplineUpdate(_DisciplineHours):
    section_id: UUID4 | None = None
    index: str | None = Field(default=None, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=500)


class DisciplineRead(_DisciplineHours):
    id: UUID4
    plan_id: UUID4
    section_id: UUID4 | None
    index: str | None
    name: str

    @computed_field  # type: ignore[prop-decorator]  # Pydantic v2 wraps a property
    @property
    def is_variative(self) -> bool:
        """Вариативная дисциплина: вариативная часть равна всем часам (o_maxN)."""
        return self.variative_hours is not None and self.variative_hours == self.total_hours


class DisciplineList(Page[DisciplineRead]):
    model_config = ConfigDict(from_attributes=True)


class DisciplineSemesterCreate(_SemesterHours):
    discipline_id: UUID4
    number: int = Field(ge=1, le=100)


class DisciplineSemesterUpdate(_SemesterHours):
    number: int | None = Field(default=None, ge=1, le=100)


class DisciplineSemesterRead(_SemesterHours):
    id: UUID4
    discipline_id: UUID4
    number: int


class DisciplineSemesterList(Page[DisciplineSemesterRead]):
    model_config = ConfigDict(from_attributes=True)


class DisciplineControlCreate(BaseModel):
    discipline_id: UUID4
    semester_id: UUID4
    control_type: Literal[1, 2, 3, 4, 5, 100]

    model_config = ConfigDict(from_attributes=True)


class DisciplineControlUpdate(BaseModel):
    semester_id: UUID4 | None = None
    control_type: Literal[1, 2, 3, 4, 5, 100] | None = None

    model_config = ConfigDict(from_attributes=True)


class DisciplineControlRead(BaseModel):
    id: UUID4
    discipline_id: UUID4
    semester_id: UUID4
    control_type: int

    @computed_field  # type: ignore[prop-decorator]  # Pydantic v2 wraps a property
    @property
    def type_name(self) -> str:
        return CONTROL_TYPES.get(self.control_type, "Другое")

    model_config = ConfigDict(from_attributes=True)


class DisciplineControlList(Page[DisciplineControlRead]):
    model_config = ConfigDict(from_attributes=True)


class DisciplineCompetencyCreate(BaseModel):
    discipline_id: UUID4
    competency_id: UUID4

    model_config = ConfigDict(from_attributes=True)


class DisciplineCompetencyUpdate(BaseModel):
    competency_id: UUID4 | None = None

    model_config = ConfigDict(from_attributes=True)


class DisciplineCompetencyRead(BaseModel):
    id: UUID4
    discipline_id: UUID4
    competency_id: UUID4

    model_config = ConfigDict(from_attributes=True)


class DisciplineCompetencyList(Page[DisciplineCompetencyRead]):
    model_config = ConfigDict(from_attributes=True)
