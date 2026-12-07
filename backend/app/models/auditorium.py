"""Группы и аудитории учебного плана (тэг Auditoriums/Row)."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.educational_plan import EducationalPlan


class AuditoriumGroup(Base):
    """Группа (категория) аудиторий: строка файла с двоеточием."""

    __tablename__ = "auditorium_groups"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("educational_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    plan: Mapped[EducationalPlan] = relationship(back_populates="auditorium_groups")
    auditoriums: Mapped[list[Auditorium]] = relationship(
        back_populates="group", cascade="all, delete-orphan"
    )


class Auditorium(Base):
    """Аудитория, отнесённая к группе учебного плана."""

    __tablename__ = "auditoriums"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("educational_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    group_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("auditorium_groups.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    num_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    plan: Mapped[EducationalPlan] = relationship(back_populates="auditoriums")
    group: Mapped[AuditoriumGroup | None] = relationship(back_populates="auditoriums")
