"""Промежуточные схемы разбора файла учебного плана."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class _ImportModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class DisciplineSemesterImport(_ImportModel):
    number: int = Field(ge=1, le=100)
    self_study_hours: int | None = None
    consultation_hours: int | None = None
    total_hours: int | None = None
    lecture_hours: int | None = None
    practice_hours: int | None = None
    lab_hours: int | None = None
    seminar_hours: int | None = None
    individual_hours: int | None = None
    group_hours: int | None = None
    course_project_hours: int | None = None
    attestation_hours: int | None = None
    project_hours: int | None = None
    controls: list[int] = Field(default_factory=list)


class DisciplineImport(_ImportModel):
    index: str | None = None
    name: str
    section_number: int | None = None
    total_hours: int | None = None
    self_study_hours: int | None = None
    consultation_hours: int | None = None
    mandatory_hours: int | None = None
    theory_hours: int | None = None
    practice_hours: int | None = None
    lab_hours: int | None = None
    seminar_hours: int | None = None
    individual_hours: int | None = None
    group_hours: int | None = None
    course_project_hours: int | None = None
    attestation_hours: int | None = None
    project_hours: int | None = None
    variative_hours: int | None = None
    competency_codes: list[int] = Field(default_factory=list)
    semesters: list[DisciplineSemesterImport] = Field(default_factory=list)


class PracticeSemesterImport(_ImportModel):
    number: int = Field(ge=1, le=100)
    hours: int
    weeks: int | None = None
    cwe: int | None = None


class PracticeImport(_ImportModel):
    index: str | None = None
    name: str
    section_number: int | None = None
    total_hours: int | None = None
    competency_codes: list[int] = Field(default_factory=list)
    semesters: list[PracticeSemesterImport] = Field(default_factory=list)


class SectionImport(_ImportModel):
    number: int
    name: str
    code: str
    group_code: int | None = None


class CompetencyImport(_ImportModel):
    code: int
    index: str
    name: str


class AuditoriumImport(_ImportModel):
    """Строка тэга Auditoriums/Row после нормализации."""

    num_order: int | None = None
    name: str
    is_group: bool = False


class PlanImportData(_ImportModel):
    """Полный результат разбора файла, готовый к сохранению."""

    file_name: str
    group_name: str | None
    spec_code: str
    spec_name: str
    fgos_version: str
    document_type: str
    program_kind: str
    ed_form: str
    year_begin: int
    fgos_number: str | None = None
    fgos_date: datetime | None = None
    ratif_number: str | None = None
    ratif_date: datetime | None = None
    ratif_name: str | None = None
    sections: list[SectionImport] = Field(default_factory=list)
    competencies: list[CompetencyImport] = Field(default_factory=list)
    disciplines: list[DisciplineImport] = Field(default_factory=list)
    practices: list[PracticeImport] = Field(default_factory=list)
    auditoriums: list[AuditoriumImport] = Field(default_factory=list)
