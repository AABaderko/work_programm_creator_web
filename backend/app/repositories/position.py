from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.position import Position
from app.models.user import User


class PositionRepository:
    """Доступ к таблице должностей."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, position_id: uuid.UUID) -> Position | None:
        result = await self._session.execute(select(Position).where(Position.id == position_id))
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> Position | None:
        result = await self._session.execute(select(Position).where(Position.code == code))
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Position]:
        result = await self._session.execute(select(Position).order_by(Position.name.asc()))
        return list(result.scalars().all())

    async def count_users(self, position_id: uuid.UUID) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(User).where(User.position_id == position_id)
        )
        return int(result.scalar_one())
