"""Дисциплины, их семестры, аттестации и компетенции."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.competency import Competency
    from app.models.educational_plan import EducationalPlan
    from app.models.plan_section import PlanSection


class Discipline(Base):
    """Дисциплина (элемент disc). Часы используются для сверки с файлом."""

    __tablename__ = "disciplines"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("educational_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("plan_sections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    index: Mapped[str | None] = mapped_column(String(50), nullable=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    total_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    self_study_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    consultation_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mandatory_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    theory_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    practice_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lab_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seminar_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    individual_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    group_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    course_project_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    attestation_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    project_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Часы вариативной части (max_Var из файла). Есть только у дисциплин
    # раздела «ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА» и его подразделов.
    # Дисциплина вариативная, если вариативная часть равна всем часам (o_maxN).
    variative_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)

    plan: Mapped[EducationalPlan] = relationship(back_populates="disciplines")
    section: Mapped[PlanSection | None] = relationship(back_populates="disciplines")
    semesters: Mapped[list[DisciplineSemester]] = relationship(
        back_populates="discipline",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    competencies: Mapped[list[DisciplineCompetency]] = relationship(
        back_populates="discipline", cascade="all, delete-orphan", passive_deletes=True
    )


class DisciplineSemester(Base):
    """Семестр дисциплины с часами по видам занятий."""

    __tablename__ = "discipline_semesters"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    discipline_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("disciplines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    self_study_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    consultation_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lecture_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    practice_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    lab_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seminar_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    individual_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    group_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    course_project_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    attestation_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    project_hours: Mapped[int | None] = mapped_column(Integer, nullable=True)

    discipline: Mapped[Discipline] = relationship(back_populates="semesters")
    controls: Mapped[list[DisciplineControl]] = relationship(
        back_populates="semester", cascade="all, delete-orphan", passive_deletes=True
    )


class DisciplineControl(Base):
    """Тип промежуточной аттестации семестра дисциплины."""

    __tablename__ = "discipline_controls"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    discipline_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("disciplines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    semester_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("discipline_semesters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    control_type: Mapped[int] = mapped_column(Integer, nullable=False)

    discipline: Mapped[Discipline] = relationship()
    semester: Mapped[DisciplineSemester] = relationship(back_populates="controls")


class DisciplineCompetency(Base):
    """Связь дисциплины с компетенцией."""

    __tablename__ = "discipline_competencies"
    __table_args__ = (
        UniqueConstraint("discipline_id", "competency_id", name="uq_discipline_competency"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    discipline_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("disciplines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    competency_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("competencies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    discipline: Mapped[Discipline] = relationship(back_populates="competencies")
    competency: Mapped[Competency] = relationship()
