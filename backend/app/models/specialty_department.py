"""Код специальности и отделение, к которому она относится."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.department import Department


class SpecialtyDepartment(Base):
    """Одна строка на код специальности из учебных планов."""

    __tablename__ = "specialty_departments"
    __table_args__ = (UniqueConstraint("spec_code", name="uq_specialty_department_spec_code"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    spec_code: Mapped[str] = mapped_column(String(50), nullable=False)
    department_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    department: Mapped[Department | None] = relationship(lazy="selectin")
