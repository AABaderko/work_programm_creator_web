"""Учебные планы: схемы запросов и ответов."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field

from app.schemas.common import Page

PlanFileName = Annotated[str, Field(min_length=1, max_length=255)]
PlanGroup = Annotated[str, Field(min_length=1, max_length=100)]
PlanSpecCode = Annotated[str, Field(min_length=1, max_length=50)]
PlanSpecName = Annotated[str, Field(min_length=1, max_length=500)]
PlanNumber = Annotated[str, Field(min_length=1, max_length=50)]
PlanRatifName = Annotated[str, Field(min_length=1, max_length=255)]


class EducationalPlanCreate(BaseModel):
    """Создание учебного плана вручную."""

    file_name: PlanFileName
    group_name: PlanGroup | None = None
    spec_code: PlanSpecCode
    spec_name: PlanSpecName
    fgos_version: Literal["4"] = "4"
    document_type: Literal["спо", "нпо"] = "спо"
    program_kind: Literal["профессия", "специальность"] = "специальность"
    ed_form: Literal["очная", "заочная"]
    # Переключатель «Обязательные дифференцированные зачеты».
    mandatory_diff_credits: bool = True
    year_begin: int = Field(ge=1900, le=2100)
    fgos_number: PlanNumber | None = None
    fgos_date: date | None = None
    ratif_number: PlanNumber | None = None
    ratif_date: date | None = None
    ratif_name: PlanRatifName | None = None
    changed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class EducationalPlanUpdate(BaseModel):
    """Редактирование метаданных учебного плана."""

    file_name: PlanFileName | None = None
    group_name: PlanGroup | None = None
    spec_code: PlanSpecCode | None = None
    spec_name: PlanSpecName | None = None
    document_type: Literal["спо", "нпо"] | None = None
    program_kind: Literal["профессия", "специальность"] | None = None
    ed_form: Literal["очная", "заочная"] | None = None
    year_begin: int | None = Field(default=None, ge=1900, le=2100)
    mandatory_diff_credits: bool | None = None
    fgos_number: PlanNumber | None = None
    fgos_date: date | None = None
    ratif_number: PlanNumber | None = None
    ratif_date: date | None = None
    ratif_name: PlanRatifName | None = None
    changed_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class EducationalPlanRead(BaseModel):
    """Учебный план в таблице справочников."""

    id: UUID4
    file_name: str
    file_id: UUID4 | None = None
    group_name: str | None
    spec_code: str
    spec_name: str
    fgos_version: str
    document_type: str
    program_kind: Literal["профессия", "специальность"]
    ed_form: str
    year_begin: int
    mandatory_diff_credits: bool
    fgos_number: str | None
    fgos_date: date | None
    ratif_number: str | None
    ratif_date: date | None
    ratif_name: str | None
    uploaded_at: datetime
    changed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class EducationalPlanList(Page[EducationalPlanRead]):
    """Список учебных планов с пагинацией."""

    model_config = ConfigDict(from_attributes=True)
