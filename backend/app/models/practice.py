"""Практики, их семестры и компетенции."""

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


class Practice(Base):
    """Практика (элемент practice внутри block)."""

    __tablename__ = "practices"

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

    plan: Mapped[EducationalPlan] = relationship(back_populates="practices")
    section: Mapped[PlanSection | None] = relationship(back_populates="practices")
    semesters: Mapped[list[PracticeSemester]] = relationship(
        back_populates="practice", cascade="all, delete-orphan", passive_deletes=True
    )
    competencies: Mapped[list[PracticeCompetency]] = relationship(
        back_populates="practice", cascade="all, delete-orphan", passive_deletes=True
    )


class PracticeSemester(Base):
    """Семестр практики (только с часами)."""

    __tablename__ = "practice_semesters"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    practice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("practices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    hours: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weeks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cwe: Mapped[int | None] = mapped_column(Integer, nullable=True)

    practice: Mapped[Practice] = relationship(back_populates="semesters")


class PracticeCompetency(Base):
    """Связь практики с компетенцией."""

    __tablename__ = "practice_competencies"
    __table_args__ = (
        UniqueConstraint("practice_id", "competency_id", name="uq_practice_competency"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    practice_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("practices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    competency_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("competencies.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    practice: Mapped[Practice] = relationship(back_populates="competencies")
    competency: Mapped[Competency] = relationship()
