"""Компетенции учебного плана."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.educational_plan import EducationalPlan


class Competency(Base):
    """Компетенция из тэга Competences/item."""

    __tablename__ = "competencies"
    __table_args__ = (UniqueConstraint("plan_id", "code", name="uq_competency_plan_code"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("educational_plans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    index: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(1000), nullable=False)
    code: Mapped[int] = mapped_column(Integer, nullable=False)

    plan: Mapped[EducationalPlan] = relationship(back_populates="competencies")
