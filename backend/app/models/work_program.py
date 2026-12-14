"""Созданная рабочая программа, примерные программы и данные этапов."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base, UserFkType
from app.models.sample_program_content import SampleProgramContent

if TYPE_CHECKING:
    from app.models.discipline import Discipline
    from app.models.educational_plan import EducationalPlan
    from app.models.stored_file import StoredFile
    from app.models.user import User

JsonType = JSON().with_variant(JSONB, "postgresql")

COMPETENCY_KIND_SKILL = "skill"
COMPETENCY_KIND_KNOWLEDGE = "knowledge"

ASSESSMENT_SECTION_SKILLS = "skills"
ASSESSMENT_SECTION_KNOWLEDGE = "knowledge"
ASSESSMENT_COLUMN_RESULT = "result"
ASSESSMENT_COLUMN_CRITERIA = "criteria"
ASSESSMENT_COLUMN_METHOD = "method"

THEME_ENTRY_CONTENT = "content"
THEME_ENTRY_LECTURE = "lecture"
THEME_ENTRY_PRACTICE = "practice"
THEME_ENTRY_LAB = "lab"
THEME_ENTRY_SELF_STUDY = "self_study"
THEME_ENTRY_INDIVIDUAL_PROJECT = "individual_project"


class SampleProgram(Base):
    """Загруженная примерная рабочая программа, переиспользуемая по дисциплине."""

    __tablename__ = "sample_programs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    discipline_code: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    discipline_name: Mapped[str] = mapped_column(String(500), nullable=False, index=True)
    # Статус обработки ИИ: processing (идёт), ready (готово), failed (ошибка).
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="processing")
    ai_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Код специальности, извлечённый ИИ из файла (для сверки с учебным планом).
    spec_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True
    )
    preview_pdf_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True
    )
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UserFkType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    file: Mapped[StoredFile | None] = relationship(lazy="selectin", foreign_keys=[file_id])
    preview_pdf_file: Mapped[StoredFile | None] = relationship(
        lazy="selectin", foreign_keys=[preview_pdf_file_id]
    )
    created_by: Mapped[User | None] = relationship(lazy="selectin")
    # Отдельные программы, найденные ИИ в файле (в файле их может быть несколько).
    contents: Mapped[list[SampleProgramContent]] = relationship(
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="SampleProgramContent.position",
    )


class WorkProgram(Base):
    """Черновик или готовая рабочая программа по дисциплине учебного плана."""

    __tablename__ = "work_programs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("educational_plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    discipline_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("disciplines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        UserFkType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    year_begin: Mapped[int] = mapped_column(Integer, nullable=False)
    group_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Наибольший достигнутый этап: переключаться можно только на него и раньше.
    current_step: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sample_program_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("sample_programs.id", ondelete="SET NULL"), nullable=True
    )
    # Часы дисциплины: максимальная нагрузка, практическая подготовка и строки таблицы.
    hours: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    # Ответственные лица, сохранённые текстом (снимок справочников на этапе 1).
    responsible: Mapped[list[dict[str, Any]]] = mapped_column(
        JsonType, nullable=False, default=list
    )
    # Выбранные аудитории учебного плана для материально-технического обеспечения.
    auditorium_ids: Mapped[list[str]] = mapped_column(JsonType, nullable=False, default=list)
    docx_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True
    )
    pdf_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    plan: Mapped[EducationalPlan] = relationship(lazy="selectin")
    discipline: Mapped[Discipline] = relationship(lazy="selectin")
    created_by: Mapped[User | None] = relationship(lazy="selectin")
    sample_program: Mapped[SampleProgram | None] = relationship(lazy="selectin")
    docx_file: Mapped[StoredFile | None] = relationship(
        lazy="selectin", foreign_keys=[docx_file_id]
    )
    pdf_file: Mapped[StoredFile | None] = relationship(lazy="selectin", foreign_keys=[pdf_file_id])
    competency_rows: Mapped[list[WorkProgramCompetencyRow]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="WorkProgramCompetencyRow.position"
    )
    sections: Mapped[list[WorkProgramSection]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="WorkProgramSection.position"
    )
    assessment_rows: Mapped[list[WorkProgramAssessmentRow]] = relationship(
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="WorkProgramAssessmentRow.position",
    )
    # Прикреплённые источники справочника изданий с датой обращения.
    editions: Mapped[list[WorkProgramEdition]] = relationship(
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="WorkProgramEdition.position",
    )


EDITION_CATEGORY_MAIN = "main"
EDITION_CATEGORY_ADDITIONAL = "additional"


class WorkProgramEdition(Base):
    """Источник справочника изданий, прикреплённый к рабочей программе.

    Дата обращения задаётся внутри программы, чтобы у общих источников
    она была своя у каждой программы. Категория отделяет основные источники
    от дополнительных (в документе это отдельная глава «Дополнительные источники»).
    """

    __tablename__ = "work_program_editions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    work_program_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    publication_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("publications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    access_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    category: Mapped[str] = mapped_column(
        String(16), nullable=False, default=EDITION_CATEGORY_MAIN, server_default="main"
    )


class WorkProgramCompetencyRow(Base):
    """Строка умения или знания, привязанная к компетенции дисциплины."""

    __tablename__ = "work_program_competency_rows"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    work_program_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    competency_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("competencies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class WorkProgramSection(Base):
    """Раздел тематического плана внутри семестра."""

    __tablename__ = "work_program_sections"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    work_program_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    semester: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    themes: Mapped[list[WorkProgramTheme]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="WorkProgramTheme.position"
    )


class WorkProgramTheme(Base):
    """Тема тематического плана, входящая в раздел."""

    __tablename__ = "work_program_themes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    work_program_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_program_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    semester: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Часы строки «Содержание» — свободные часы темы до распределения по занятиям.
    total_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    theory_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    practice_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    self_study_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Коды компетенций темы; пустой список означает «все компетенции дисциплины».
    competency_codes: Mapped[list[str]] = mapped_column(
        JsonType, nullable=False, default=list, server_default="[]"
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    entries: Mapped[list[WorkProgramThemeEntry]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="WorkProgramThemeEntry.position"
    )


class WorkProgramThemeEntry(Base):
    """Запись темы: лекция, практическая, лабораторная или самостоятельная работа."""

    __tablename__ = "work_program_theme_entries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    theme_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_program_themes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    hours: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class WorkProgramAssessmentRow(Base):
    """Строка одного из независимых столбцов контроля и оценки."""

    __tablename__ = "work_program_assessment_rows"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    work_program_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section: Mapped[str] = mapped_column(String(20), nullable=False)
    column: Mapped[str] = mapped_column(String(20), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
