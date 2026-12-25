"""Схемы календарно-тематических планов (КТП)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class GoalSegment(BaseModel):
    """Сегмент шаблона цели: статический текст, поле заполнения или выбор варианта."""

    id: str = Field(min_length=1, max_length=50)
    type: Literal["text", "fill", "choice"]
    text: str = Field(default="", max_length=1000)
    options: list[str] = Field(default_factory=list, max_length=10)


class GoalTemplate(BaseModel):
    """Шаблон цели: базовый текст (редактируется в настройках) с местами для заполнения.

    Абзацев может быть несколько; в каждом — последовательность сегментов.
    """

    paragraphs: list[list[GoalSegment]] = Field(min_length=1, max_length=20)


class LessonTypeConfig(BaseModel):
    """Тип занятия внутри вида: название + свой шаблон цели."""

    name: str = Field(min_length=1, max_length=100)
    goal_template: GoalTemplate | None = None


class LessonKindConfig(BaseModel):
    """Конфигурация вида занятия КТП: один и более типов занятий."""

    code: str = Field(min_length=1, max_length=100)
    name: str = Field(min_length=1, max_length=200)
    hour_sources: list[str] = Field(default_factory=list)
    numbered: bool = False
    lesson_types: list[LessonTypeConfig] = Field(min_length=1, max_length=20)
    enabled: bool = True


class CalendarPlanSettingsRead(BaseModel):
    lesson_kinds: list[LessonKindConfig]
    updated_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class CalendarPlanSettingsUpdate(BaseModel):
    lesson_kinds: list[LessonKindConfig] = Field(min_length=1)


class LessonWrite(BaseModel):
    theme_title: str = Field(default="", max_length=1000)
    hours: int = Field(default=1, ge=1, le=1000)
    lesson_kind: str = Field(default="", max_length=100)
    lesson_type: str = Field(default="", max_length=100)
    goal_data: dict[str, Any] | None = None
    homework: str | None = Field(default=None, max_length=5000)
    source_theme_id: uuid.UUID | None = None
    source_entry_id: uuid.UUID | None = None


class LessonPartialUpdate(BaseModel):
    """Автосохранение одного занятия: все поля опциональны."""

    theme_title: str | None = Field(default=None, max_length=1000)
    hours: int | None = Field(default=None, ge=1, le=1000)
    lesson_kind: str | None = Field(default=None, max_length=100)
    lesson_type: str | None = Field(default=None, max_length=100)
    goal_data: dict[str, Any] | None = None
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
    goal_data: dict[str, Any] | None = None
    is_locked: bool = False
    rp_section_title: str | None = None
    rp_section_number: int | None = None
    rp_section_id: uuid.UUID | None = None
    rp_section_hours_text: str | None = None
    rp_theme_title: str | None = None
    rp_theme_number: str | None = None
    rp_theme_hours_text: str | None = None
    theme_available_kinds: list[str] = Field(default_factory=list)


class LessonCreatePayload(BaseModel):
    """Создание занятия: для занятий в темах указывается занятие-якорь,
    для занятий курсового проектирования — семестр."""

    after_lesson_id: uuid.UUID | None = None
    theme_title: str = Field(default="", max_length=1000)
    hours: int = Field(default=1, ge=1, le=1000)
    lesson_kind: str = Field(default="", max_length=100)
    lesson_type: str = Field(default="", max_length=100)
    goal_data: dict[str, Any] | None = None
    homework: str | None = Field(default=None, max_length=5000)
    semester: int | None = None


class LessonSplitPayload(BaseModel):
    """Разбивка занятия: часть часов уходит в новую строку после текущей."""

    hours: int = Field(ge=1, le=1000)


class LessonMovePayload(BaseModel):
    """Перемещение занятия на позицию вверх/вниз в пределах темы."""

    direction: Literal["up", "down"]

    model_config = ConfigDict(from_attributes=True)


class CalendarPlanCreate(BaseModel):
    work_program_id: uuid.UUID
    course: int | None = Field(default=None, ge=1, le=20)


class CalendarPlanUpdate(BaseModel):
    """Редактируемые пользователем титульные поля (остальные наследуются от РП)."""

    deputy_director_name: str | None = Field(default=None, max_length=255)
    teacher_name: str | None = Field(default=None, max_length=255)
    cmk_chair_name: str | None = Field(default=None, max_length=255)
    # Возврат подписи к значению по связи (из рабочей программы).
    reset_teacher: bool = False
    reset_deputy: bool = False
    reset_cmk: bool = False
    group_name: str | None = Field(default=None, max_length=100)
    academic_year: str | None = Field(default=None, max_length=20)


class HoursTableCell(BaseModel):
    """Сравнение часов за семестр: план из РП и выставлено в КТП."""

    semester: int
    plan: int
    used: int


class HoursTableRow(BaseModel):
    """Строка таблицы часов по типу часов: план / выставлено."""

    source: str
    label: str
    cells: list[HoursTableCell]
    total_plan: int
    total_used: int
    exceeded: bool
    # Часы недобраны: в каком-то семестре выставлено меньше плана.
    underfilled: bool = False
    split: bool = True


class ThemeHoursCell(BaseModel):
    """Часы вида внутри темы: план из РП и выставлено в занятиях."""

    source: str
    label: str
    plan: int
    used: int


class ThemeHoursStatus(BaseModel):
    """Итог часов по теме РП по видам часов (как в сводной таблице)."""

    theme_id: uuid.UUID
    underfilled: bool
    exceeded: bool
    cells: list[ThemeHoursCell]


class SectionHoursStatus(BaseModel):
    """Итог часов по разделу РП по видам часов (сумма по его темам)."""

    section_id: uuid.UUID
    underfilled: bool
    exceeded: bool
    cells: list[ThemeHoursCell]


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
    hours_table: list[HoursTableRow] = Field(default_factory=list)
    # Расхождения выставленных часов с планом: непустой список запрещает генерацию.
    hours_mismatches: list[str] = Field(default_factory=list)
    theme_hours_status: list[ThemeHoursStatus] = Field(default_factory=list)
    section_hours_status: list[SectionHoursStatus] = Field(default_factory=list)
    linked_teacher_name: str | None = None
    linked_deputy_director_name: str | None = None
    linked_cmk_chair_name: str | None = None


class CalendarPlanList(BaseModel):
    items: list[CalendarPlanRead]
    total: int
