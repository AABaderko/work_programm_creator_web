from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from fastapi_users_db_sqlalchemy import SQLAlchemyBaseUserTableUUID
from sqlalchemy import DateTime, ForeignKey, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.role import Role

if TYPE_CHECKING:
    from app.models.cmk import Cmk
    from app.models.position import Position


class User(SQLAlchemyBaseUserTableUUID, Base):
    """Пользователь приложения: логин, пароль, email, роль, ФИО, должность, ЦМК."""

    __tablename__ = "users"

    login: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("roles.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    position_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("positions.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
    )
    cmk_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("cmks.id", ondelete="RESTRICT"),
        index=True,
        nullable=True,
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

    role: Mapped[Role] = relationship(back_populates="users", lazy="joined")
    position: Mapped[Position | None] = relationship(lazy="joined")
    # selectin: связь циклическая (ЦМК -> председатель -> пользователь),
    # joined-загрузка обрывается на цикле и даёт MissingGreenlet при сериализации.
    cmk: Mapped[Cmk | None] = relationship(
        back_populates="users", foreign_keys=[cmk_id], lazy="selectin"
    )
