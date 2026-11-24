from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cmk import Cmk
from app.models.user import User

_CMK_LOAD_OPTIONS = (selectinload(Cmk.chair),)


class CmkRepository:
    """Доступ к таблице ЦМК."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, cmk_id: uuid.UUID) -> Cmk | None:
        result = await self._session.execute(
            select(Cmk).options(*_CMK_LOAD_OPTIONS).where(Cmk.id == cmk_id)
        )
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> Cmk | None:
        result = await self._session.execute(select(Cmk).where(Cmk.code == code))
        return result.scalar_one_or_none()

    async def list_all(self) -> list[Cmk]:
        result = await self._session.execute(
            select(Cmk).options(*_CMK_LOAD_OPTIONS).order_by(Cmk.name.asc())
        )
        return list(result.scalars().unique().all())

    async def count_members(self, cmk_id: uuid.UUID) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(User).where(User.cmk_id == cmk_id)
        )
        return int(result.scalar_one())
