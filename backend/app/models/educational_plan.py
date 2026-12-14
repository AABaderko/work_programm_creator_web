"""Учебный план, загруженный из файла .osf/.onf."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Uuid, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.plan_constants import DOCUMENT_TYPE_SPO, PROGRAM_KIND_SPECIALTY
from app.db.base import Base

if TYPE_CHECKING:
    from app.models.auditorium import Auditorium, AuditoriumGroup
    from app.models.competency import Competency
    from app.models.discipline import Discipline
    from app.models.plan_section import PlanSection
    from app.models.practice import Practice
    from app.models.stored_file import StoredFile


class EducationalPlan(Base):
    """Метаданные учебного плана и даты из файла."""

    __tablename__ = "educational_plans"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    group_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    spec_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    spec_name: Mapped[str] = mapped_column(String(500), nullable=False)
    fgos_version: Mapped[str] = mapped_column(String(10), nullable=False, default="4")
    document_type: Mapped[str] = mapped_column(
        String(10), nullable=False, default=DOCUMENT_TYPE_SPO
    )
    program_kind: Mapped[str] = mapped_column(
        String(20), nullable=False, default=PROGRAM_KIND_SPECIALTY
    )
    # Переключатель «Обязательные дифференцированные зачеты»: если включен,
    # последняя лекция семестра идет в счет дифференцированного зачета,
    # когда часы аттестации в плане не указаны.
    mandatory_diff_credits: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    ed_form: Mapped[str] = mapped_column(String(20), nullable=False)
    year_begin: Mapped[int] = mapped_column(Integer, nullable=False)
    fgos_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    fgos_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ratif_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    ratif_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Кто одобрил план (Ratif/@WhoRatif), например «Педагогического Совета».
    ratif_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True, index=True
    )

    file: Mapped[StoredFile | None] = relationship()

    sections: Mapped[list[PlanSection]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    disciplines: Mapped[list[Discipline]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    practices: Mapped[list[Practice]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    competencies: Mapped[list[Competency]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    auditorium_groups: Mapped[list[AuditoriumGroup]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    auditoriums: Mapped[list[Auditorium]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
