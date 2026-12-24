"""Модели календарно-тематического плана (КТП)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.stored_file import StoredFile
    from app.models.user import User
    from app.models.work_program import WorkProgram

JsonType = JSON().with_variant(JSONB, "postgresql")


class CalendarPlan(Base):
    """КТП, созданный на основе готовой рабочей программы для одного курса."""

    __tablename__ = "calendar_plans"
    __table_args__ = (
        UniqueConstraint("work_program_id", "course", name="uq_calendar_plans_work_program_course"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    work_program_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("work_programs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course: Mapped[int] = mapped_column(Integer, nullable=False)
    semesters: Mapped[list[int]] = mapped_column(JsonType, nullable=False, default=list)
    discipline_name: Mapped[str] = mapped_column(String(500), nullable=False, default="")

    # Титульные данные (наследуются от РП; изменённые пользователем фиксируются флагами).
    specialty_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    specialty_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    specialty_name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    discipline_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    group_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    academic_year: Mapped[str | None] = mapped_column(String(20), nullable=True)
    deputy_director_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    teacher_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cmk_chair_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    teacher_overridden: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    deputy_overridden: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    cmk_overridden: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    docx_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True
    )
    pdf_file_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("stored_files.id", ondelete="SET NULL"), nullable=True
    )

    created_by_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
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

    work_program: Mapped[WorkProgram] = relationship(lazy="selectin")
    created_by: Mapped[User | None] = relationship(lazy="selectin")
    docx_file: Mapped[StoredFile | None] = relationship(
        foreign_keys=[docx_file_id], lazy="selectin"
    )
    pdf_file: Mapped[StoredFile | None] = relationship(foreign_keys=[pdf_file_id], lazy="selectin")
    lessons: Mapped[list[CalendarPlanLesson]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        lazy="selectin",
        order_by="CalendarPlanLesson.position",
    )


class CalendarPlanLesson(Base):
    """Строка занятия КТП."""

    __tablename__ = "calendar_plan_lessons"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("calendar_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lesson_number: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    theme_title: Mapped[str] = mapped_column(String(1000), nullable=False)
    hours: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lesson_type: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    lesson_kind: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    homework: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_theme_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    source_entry_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    semester: Mapped[int | None] = mapped_column(Integer, nullable=True)
    work_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    goal_data: Mapped[dict[str, Any] | None] = mapped_column(JsonType, nullable=True)
    is_locked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    plan: Mapped[CalendarPlan] = relationship(back_populates="lessons")


class CalendarPlanSettings(Base):
    """Singleton-настройки КТП: виды занятий, типы, нумерация, шаблоны целей."""

    __tablename__ = "calendar_plan_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    lesson_kinds: Mapped[list[dict[str, Any]]] = mapped_column(
        JsonType, nullable=False, default=list
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
