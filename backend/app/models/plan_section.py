"""Базовые и плановые разделы disciplin."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.discipline import Discipline
    from app.models.educational_plan import EducationalPlan
    from app.models.practice import Practice


class BaseSection(Base):
    """Постоянный справочник разделов: id совпадает с code из файла."""

    __tablename__ = "base_sections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("base_sections.id", ondelete="SET NULL"), nullable=True
    )


class PlanSection(Base):
    """Раздел конкретного учебного плана (code из файла)."""

    __tablename__ = "plan_sections"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("educational_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    group_code: Mapped[int | None] = mapped_column(Integer, nullable=True)

    plan: Mapped[EducationalPlan] = relationship(back_populates="sections")
    disciplines: Mapped[list[Discipline]] = relationship(back_populates="section")
    practices: Mapped[list[Practice]] = relationship(back_populates="section")
