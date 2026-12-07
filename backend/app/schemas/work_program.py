"""Рабочие программы: запросы и ответы API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field, field_validator

from app.core.practical_components import HOUR_COMPONENT_CODES
from app.core.work_program_text import has_letter_edges, normalize_row_text
from app.schemas.common import Page

CompetencyKind = Literal["skill", "knowledge"]
AssessmentSection = Literal["skills", "knowledge"]
AssessmentColumn = Literal["result", "criteria", "method"]
AttestationType = Literal["проект", "работа"]

MAX_STEP = 8


class WorkProgramCreate(BaseModel):
    """Запрос на создание черновика рабочей программы."""

    plan_id: UUID4
    discipline_id: UUID4
    group_name: str | None = Field(default=None, max_length=100)

    model_config = ConfigDict(from_attributes=True)


class SampleProgramRead(BaseModel):
    """Примерная рабочая программа, доступная для выбора."""

    id: UUID4
    discipline_code: str | None
    discipline_name: str
    file_name: str | None
    preview_file_name: str | None
    has_preview_pdf: bool
    created_by_name: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HoursRowRead(BaseModel):
    """Строка таблицы объёма учебной дисциплины."""

    key: str
    label: str
    hours: int

    model_config = ConfigDict(from_attributes=True)


class HoursRead(BaseModel):
    """Часы дисциплины, сохранённые пользователем."""

    total_max: int
    practice_total: int
    practical_components: list[str]
    attestation_type: AttestationType | None
    # Тип задан учебным планом — редактировать его нельзя.
    attestation_type_locked: bool = False
    rows: list[HoursRowRead]

    model_config = ConfigDict(from_attributes=True)


class HoursRowUpdate(BaseModel):
    """Строка таблицы часов в запросе."""

    key: str = Field(min_length=1, max_length=50)
    label: str = Field(min_length=1, max_length=200)
    hours: int = Field(ge=0)


class HoursUpdate(BaseModel):
    """Обновление часов дисциплины."""

    total_max: int = Field(ge=0)
    practical_components: list[str] = Field(default_factory=list)
    attestation_type: AttestationType | None = None
    rows: list[HoursRowUpdate]


class CompetencyRowWrite(BaseModel):
    """Строка умения или знания в запросе."""

    competency_id: UUID4
    kind: CompetencyKind
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        text = normalize_row_text(value)
        if not has_letter_edges(text):
            raise ValueError("Строка должна начинаться и заканчиваться буквой")
        return text


class CompetencyRowRead(CompetencyRowWrite):
    """Сохранённая строка умения или знания."""

    id: UUID4
    position: int

    model_config = ConfigDict(from_attributes=True)


class ThemeEntryWrite(BaseModel):
    """Запись темы: лекция, практическая, лабораторная или самостоятельная работа."""

    kind: Literal["content", "lecture", "practice", "lab", "self_study"]
    title: str | None = Field(default=None, max_length=500)
    hours: int = Field(default=0, ge=0)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = normalize_row_text(value)
        return normalized or None


class ThemeEntryRead(ThemeEntryWrite):
    """Сохранённая запись темы с автоматической подписью."""

    id: UUID4
    label: str
    position: int

    model_config = ConfigDict(from_attributes=True)


class ThemeWrite(BaseModel):
    """Тема тематического плана в запросе."""

    title: str = Field(min_length=1, max_length=500)
    content: str | None = Field(default=None, max_length=5000)
    total_hours: int = Field(default=0, ge=0)
    # Пустой список — тема использует все компетенции дисциплины.
    competency_codes: list[str] = Field(default_factory=list, max_length=50)
    entries: list[ThemeEntryWrite] = Field(default_factory=list)

    @field_validator("title", "content")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = normalize_row_text(value)
        return normalized or None

    @field_validator("competency_codes")
    @classmethod
    def strip_codes(cls, value: list[str]) -> list[str]:
        return [code.strip()[:100] for code in value if code.strip()]


class ThemeRead(BaseModel):
    """Сохранённая тема тематического плана."""

    title: str
    content: str | None
    total_hours: int
    competency_codes: list[str]
    id: UUID4
    number: str
    position: int
    effective_hours: int
    entries: list[ThemeEntryRead]

    model_config = ConfigDict(from_attributes=True)


class SectionWrite(BaseModel):
    """Раздел тематического плана в запросе."""

    semester: int = Field(ge=1, le=12)
    title: str = Field(default="", max_length=500)
    themes: list[ThemeWrite] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        return normalize_row_text(value)


class SectionRead(BaseModel):
    """Сохранённый раздел с вычисленными номерами и часами."""

    semester: int
    title: str
    id: UUID4
    number: int
    position: int
    total_hours: int
    practical_hours: int
    self_study_hours: int
    has_practical_lab: bool
    themes: list[ThemeRead]

    model_config = ConfigDict(from_attributes=True)


class AssessmentRowWrite(BaseModel):
    """Строка одного из независимых столбцов контроля и оценки."""

    section: AssessmentSection
    column: AssessmentColumn
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        text = normalize_row_text(value)
        if not text:
            raise ValueError("Строка не может быть пустой")
        return text


class AssessmentRowRead(AssessmentRowWrite):
    """Сохранённая строка контроля и оценки."""

    id: UUID4
    position: int

    model_config = ConfigDict(from_attributes=True)


class ResponsiblePersonRead(BaseModel):
    """Ответственное лицо, подписывающее программу."""

    label: str
    full_name: str | None


class WorkProgramCompetencyRead(BaseModel):
    """Компетенция дисциплины для редактора."""

    id: UUID4
    index: str
    code: int
    name: str

    model_config = ConfigDict(from_attributes=True)


class SemesterHoursRead(BaseModel):
    """Часы дисциплины по семестру из учебного плана."""

    number: int
    total_hours: int
    theory_hours: int
    practice_hours: int
    lab_hours: int
    self_study_hours: int


class ValidationItemRead(BaseModel):
    """Ошибка, мешающая продвижению или генерации файлов."""

    step: int
    message: str


class WorkProgramRead(BaseModel):
    """Краткая запись рабочей программы для списка."""

    id: UUID4
    plan_id: UUID4
    discipline_id: UUID4
    created_by_id: UUID4 | None
    created_by_name: str | None
    year_begin: int
    group_name: str | None
    spec_code: str
    spec_name: str
    discipline_index: str | None
    discipline_name: str
    current_step: int
    is_completed: bool
    verified: bool
    created_at: datetime
    updated_at: datetime
    has_docx: bool
    has_pdf: bool
    docx_file_name: str | None
    pdf_file_name: str | None

    model_config = ConfigDict(from_attributes=True)


class WorkProgramDetail(WorkProgramRead):
    """Полная запись со всеми сохранёнными данными этапов."""

    sample_program: SampleProgramRead | None
    hours: HoursRead
    competency_rows: list[CompetencyRowRead]
    sections: list[SectionRead]
    material_support: list[str]
    editions: list[str]
    assessment_rows: list[AssessmentRowRead]
    responsible: list[ResponsiblePersonRead]
    competencies: list[WorkProgramCompetencyRead]
    discipline_total_hours: int
    discipline_semesters: list[SemesterHoursRead]
    validation_errors: list[ValidationItemRead]
    generation_errors: list[ValidationItemRead]

    model_config = ConfigDict(from_attributes=True)


class WorkProgramUpdate(BaseModel):
    """Частичное обновление данных рабочей программы."""

    group_name: str | None = Field(default=None, max_length=100)
    verified: bool | None = None
    sample_program_id: UUID4 | None = None
    hours: HoursUpdate | None = None
    competency_rows: list[CompetencyRowWrite] | None = None
    sections: list[SectionWrite] | None = None
    material_support: list[str] | None = None
    editions: list[str] | None = None
    assessment_rows: list[AssessmentRowWrite] | None = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("material_support", "editions")
    @classmethod
    def normalize_list(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [item for item in (normalize_row_text(raw) for raw in value) if item]


class WorkProgramAdvance(BaseModel):
    """Запрос на переход к следующему этапу."""

    step: int = Field(ge=1, le=MAX_STEP)


class WorkProgramValidationRead(BaseModel):
    """Результат проверки перед генерацией файлов."""

    errors: list[ValidationItemRead]
    can_generate: bool


class PracticalSettingsRead(BaseModel):
    """Глобальные правила практической подготовки."""

    practical_components: list[str]
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class PracticalSettingsUpdate(BaseModel):
    """Обновление правил практической подготовки."""

    practical_components: list[str] = Field(min_length=1)

    @field_validator("practical_components")
    @classmethod
    def validate_components(cls, value: list[str]) -> list[str]:
        allowed = set(HOUR_COMPONENT_CODES)
        unknown = [item for item in value if item not in allowed]
        if unknown:
            raise ValueError(f"Неизвестные виды работы: {', '.join(unknown)}")
        # Сохраняем порядок таблицы часов, без дублей.
        return [code for code in HOUR_COMPONENT_CODES if code in set(value)]


class WorkProgramList(Page[WorkProgramRead]):
    """Список рабочих программ с пагинацией."""

    model_config = ConfigDict(from_attributes=True)


class SampleProgramList(Page[SampleProgramRead]):
    """Список примерных программ с пагинацией."""

    model_config = ConfigDict(from_attributes=True)


class AvailableDisciplineRead(BaseModel):
    """Дисциплина, для которой ещё нет рабочей программы."""

    id: UUID4
    plan_id: UUID4
    index: str | None
    name: str
    total_hours: int | None

    model_config = ConfigDict(from_attributes=True)


__all__ = [
    "AssessmentRowRead",
    "AssessmentRowWrite",
    "AvailableDisciplineRead",
    "CompetencyRowRead",
    "CompetencyRowWrite",
    "HoursRead",
    "HoursRowRead",
    "HoursRowUpdate",
    "HoursUpdate",
    "MAX_STEP",
    "PracticalSettingsRead",
    "PracticalSettingsUpdate",
    "ResponsiblePersonRead",
    "SampleProgramList",
    "SampleProgramRead",
    "SemesterHoursRead",
    "ThemeRead",
    "ThemeWrite",
    "ValidationItemRead",
    "WorkProgramAdvance",
    "WorkProgramCompetencyRead",
    "WorkProgramCreate",
    "WorkProgramDetail",
    "WorkProgramList",
    "WorkProgramRead",
    "WorkProgramUpdate",
    "WorkProgramValidationRead",
]
