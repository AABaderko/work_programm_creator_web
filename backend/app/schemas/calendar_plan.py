"""Схемы календарно-тематических планов (КТП)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LessonKindConfig(BaseModel):
    """Конфигурация вида занятия КТП."""

    code: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    lesson_type: str = Field(default="", max_length=100)
    hour_sources: list[str] = Field(default_factory=list)
    numbered: bool = False
    number_prefix: str = Field(default="", max_length=100)
    goal_template: str = Field(default="", max_length=2000)
    enabled: bool = True


class CalendarPlanSettingsRead(BaseModel):
    lesson_kinds: list[LessonKindConfig]
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class CalendarPlanSettingsUpdate(BaseModel):
    lesson_kinds: list[LessonKindConfig] = Field(min_length=1)


class LessonWrite(BaseModel):
    theme_title: str = Field(default="", max_length=1000)
    hours: int = Field(default=0, ge=0)
    lesson_kind: str = Field(default="", max_length=100)
    goal: str | None = Field(default=None, max_length=5000)
    homework: str | None = Field(default=None, max_length=5000)
    source_theme_id: uuid.UUID | None = None
    source_entry_id: uuid.UUID | None = None


class LessonPartialUpdate(BaseModel):
    """Автосохранение одного занятия: все поля опциональны."""

    theme_title: str | None = Field(default=None, max_length=1000)
    hours: int | None = Field(default=None, ge=0, le=1000)
    lesson_kind: str | None = Field(default=None, max_length=100)
    goal: str | None = Field(default=None, max_length=5000)
    homework: str | None = Field(default=None, max_length=5000)


class LessonRead(BaseModel):
    id: uuid.UUID
    position: int
    lesson_number: int
    theme_title: str
    hours: int
    lesson_type: str
    lesson_kind: str
    goal: str | None
    homework: str | None
    source_theme_id: uuid.UUID | None
    source_entry_id: uuid.UUID | None
    semester: int | None = None
    work_number: int | None = None
    rp_section_title: str | None = None
    rp_theme_title: str | None = None

    model_config = ConfigDict(from_attributes=True)


class CalendarPlanCreate(BaseModel):
    work_program_id: uuid.UUID
    course: int | None = Field(default=None, ge=1, le=20)


class CalendarPlanUpdate(BaseModel):
    """Редактируемые пользователем титульные поля (остальные наследуются от РП)."""

    deputy_director_name: str | None = Field(default=None, max_length=255)
    teacher_name: str | None = Field(default=None, max_length=255)
    cmk_chair_name: str | None = Field(default=None, max_length=255)
    group_name: str | None = Field(default=None, max_length=100)
    academic_year: str | None = Field(default=None, max_length=20)


class SemesterHoursRow(BaseModel):
    """Часы семестра по типам (для таблицы на титульной части КТП)."""

    semester: int
    lecture_hours: int = 0
    practice_hours: int = 0
    lab_hours: int = 0
    self_study_hours: int = 0
    consultation_hours: int = 0
    course_project_hours: int = 0
    individual_hours: int = 0
    seminar_hours: int = 0
    total_hours: int = 0


class CalendarPlanRead(BaseModel):
    id: uuid.UUID
    work_program_id: uuid.UUID
    course: int
    semesters: list[int]
    discipline_code: str | None = None
    discipline_name: str
    specialty_code: str | None = None
    specialty_name: str | None = None
    specialty_title: str | None
    group_name: str | None
    academic_year: str | None
    deputy_director_name: str | None
    teacher_name: str | None
    cmk_chair_name: str | None
    has_docx: bool = False
    has_pdf: bool = False
    docx_file_name: str | None = None
    pdf_file_name: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CalendarPlanDetail(CalendarPlanRead):
    lessons: list[LessonRead] = Field(default_factory=list)
    semester_hours: list[SemesterHoursRow] = Field(default_factory=list)
    hours_usage: list[SemesterHoursRow] = Field(default_factory=list)


class CalendarPlanList(BaseModel):
    items: list[CalendarPlanRead]
    total: int
