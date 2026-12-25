"""Рабочие программы: запросы и ответы API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field, field_validator

from app.core.practical_components import HOUR_COMPONENT_CODES
from app.core.work_program_text import has_letter_edges, normalize_row_text
from app.schemas.common import Page

CompetencyKind = Literal["skill", "knowledge"]
AssessmentSection = Literal["skills", "knowledge"]
AssessmentColumn = Literal["result", "criteria", "method"]
AttestationType = Literal["проект", "работа"]
EditionCategory = Literal["main", "additional"]

MAX_STEP = 8

SampleStatus = Literal["processing", "ready", "failed"]
SAMPLE_STATUS_PROCESSING: SampleStatus = "processing"
SAMPLE_STATUS_READY: SampleStatus = "ready"
SAMPLE_STATUS_FAILED: SampleStatus = "failed"


class SampleContentRead(BaseModel):
    """Отдельная программа, найденная ИИ внутри файла примерных программ."""

    id: UUID4
    position: int
    discipline_code: str | None
    discipline_name: str
    spec_code: str | None
    # Подходит ли программа для текущей РП (дисциплина и специальность совпали).
    matches: bool | None = None

    model_config = ConfigDict(from_attributes=True)


class SampleContentFullRead(SampleContentRead):
    """Извлечённое ИИ содержимое одной программы из файла."""

    sample_id: UUID4
    file_name: str | None
    status: SampleStatus
    data: SampleContentData

    model_config = ConfigDict(from_attributes=True)


class SampleCompetencyGroup(BaseModel):
    """Умения и знания одного кода компетенции из примерной программы."""

    code: str = Field(min_length=1, max_length=50)
    skills: list[str] = Field(default_factory=list, max_length=20)
    knowledge: list[str] = Field(default_factory=list, max_length=20)


class SampleEditionWrite(BaseModel):
    """Издание из примерной программы: поля ГОСТ Р 7.0.100-2018."""

    kind: Literal["book", "article", "electronic", "normative"]
    title: str = Field(min_length=1, max_length=2000)
    authors: str | None = Field(default=None, max_length=2000)
    title_info: str | None = Field(default=None, max_length=2000)
    place: str | None = Field(default=None, max_length=500)
    publisher: str | None = Field(default=None, max_length=500)
    year: int | None = Field(default=None, ge=1000, le=2100)
    pages: str | None = Field(default=None, max_length=100)
    url: str | None = Field(default=None, max_length=2000)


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
    status: SampleStatus = SAMPLE_STATUS_READY
    # Ошибка обработки ИИ, если статус failed.
    ai_error: str | None = None
    # Код специальности, извлечённый ИИ (для сверки с учебным планом).
    spec_code: str | None = None
    file_name: str | None
    preview_file_name: str | None
    has_preview_pdf: bool
    created_by_id: UUID4 | None
    created_by_name: str | None
    created_at: datetime
    # Отдельные программы внутри файла; matches считается только в контексте РП.
    contents: list[SampleContentRead] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class HoursRowRead(BaseModel):
    """Строка таблицы объёма учебной дисциплины."""

    key: str
    label: str
    hours: int
    # Источники («лекций», «практических занятий», …), из которых часы
    # перенесены в дифференцированный зачет.
    moved_from: list[str] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class HoursRead(BaseModel):
    """Часы дисциплины, сохранённые пользователем."""

    total_max: int
    practice_total: int
    practical_components: list[str]
    attestation_type: AttestationType | None
    # Тип задан учебным планом — редактировать его нельзя.
    attestation_type_locked: bool = False
    # Переключатель «Обязательные дифференцированные зачеты» из учебного плана.
    mandatory_diff_credits: bool = True
    rows: list[HoursRowRead]
    # Промежуточная аттестация, разбитая по типам из учебного плана:
    # «Промежуточная аттестация (Экзамен)», «Промежуточная аттестация (Зачет)» и т.д.
    attestation_rows: list[HoursRowRead] = Field(default_factory=list)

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
    # Заголовок занятия может быть очень длинным: преподаватель вправе
    # уместить в одном занятии десятки тем и пунктов, поэтому лимит
    # значительно больше типичных заголовков.
    title: str | None = Field(default=None, max_length=10_000)
    # Занятие не может быть пустым: минимум 1 час (строка «Содержание» —
    # отдельное поле темы и допускает ноль).
    hours: int = Field(default=1, ge=1, le=1000)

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


class ResponsiblePersonWrite(BaseModel):
    """Ручная правка ответственного лица: сохраняется готовым текстом."""

    label: str = Field(min_length=1, max_length=200)
    full_name: str | None = Field(default=None, max_length=300)


class ResponsiblePersonRead(BaseModel):
    """Ответственное лицо, подписывающее программу.

    `full_name` — сохранённый текст, `linked_full_name` — актуальное значение
    связанного справочника. Если они расходятся, пользователь может обновить
    текст по ссылке.
    """

    label: str
    full_name: str | None
    linked_full_name: str | None
    # Создателя, протокол ЦМК и приказ ФГОС менять нельзя — только справочник.
    editable: bool = True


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
    individual_project_hours: int = 0


class ValidationItemRead(BaseModel):
    """Ошибка, мешающая продвижению или генерации файлов."""

    step: int
    message: str


class EditionWrite(BaseModel):
    """Прикрепление источника справочника с датой обращения."""

    publication_id: UUID4
    access_date: date | None = None
    # Основной источник или дополнительный (отдельная глава в документе).
    category: EditionCategory = "main"

    model_config = ConfigDict(from_attributes=True)


class SampleContentData(BaseModel):
    """Структура программы, извлечённая ИИ (формат рабочих программ)."""

    sections: list[SectionWrite] = Field(default_factory=list)
    competencies: list[SampleCompetencyGroup] = Field(default_factory=list)
    assessment_rows: list[AssessmentRowWrite] = Field(default_factory=list)
    editions: list[SampleEditionWrite] = Field(default_factory=list)


class EditionRead(BaseModel):
    """Прикреплённый источник с готовой строкой ссылки."""

    publication_id: UUID4
    access_date: date | None
    category: EditionCategory
    kind: Literal["book", "article", "electronic", "normative"]
    title: str
    reference: str

    model_config = ConfigDict(from_attributes=True)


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
    discipline_semester_numbers: list[int] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class WorkProgramDetail(WorkProgramRead):
    """Полная запись со всеми сохранёнными данными этапов."""

    sample_program: SampleProgramRead | None
    hours: HoursRead
    competency_rows: list[CompetencyRowRead]
    sections: list[SectionRead]
    auditorium_ids: list[UUID4]
    editions: list[EditionRead]
    assessment_rows: list[AssessmentRowRead]
    responsible: list[ResponsiblePersonRead]
    competencies: list[WorkProgramCompetencyRead]
    discipline_total_hours: int
    discipline_semesters: list[SemesterHoursRead]
    validation_errors: list[ValidationItemRead]
    generation_errors: list[ValidationItemRead]
    # У текущего пользователя есть файлы примерных программ в обработке ИИ.
    samples_processing: bool = False

    model_config = ConfigDict(from_attributes=True)


class WorkProgramUpdate(BaseModel):
    """Частичное обновление данных рабочей программы."""

    group_name: str | None = Field(default=None, max_length=100)
    verified: bool | None = None
    sample_program_id: UUID4 | None = None
    hours: HoursUpdate | None = None
    competency_rows: list[CompetencyRowWrite] | None = None
    sections: list[SectionWrite] | None = None
    auditorium_ids: list[UUID4] | None = None
    editions: list[EditionWrite] | None = None
    assessment_rows: list[AssessmentRowWrite] | None = None
    responsible: list[ResponsiblePersonWrite] | None = None

    model_config = ConfigDict(from_attributes=True)

    @field_validator("auditorium_ids")
    @classmethod
    def normalize_auditorium_ids(cls, value: list[UUID4] | None) -> list[UUID4] | None:
        if value is None:
            return None
        # Порядок выбора сохраняем, повторы убираем.
        return list(dict.fromkeys(value))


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
    "EditionCategory",
    "HoursRead",
    "HoursRowRead",
    "HoursRowUpdate",
    "HoursUpdate",
    "MAX_STEP",
    "PracticalSettingsRead",
    "PracticalSettingsUpdate",
    "ResponsiblePersonRead",
    "ResponsiblePersonWrite",
    "SampleCompetencyGroup",
    "SampleContentData",
    "SampleContentFullRead",
    "SampleContentRead",
    "SampleEditionWrite",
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
