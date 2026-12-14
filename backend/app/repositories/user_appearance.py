"""Доступ к личным настройкам внешнего вида пользователя."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_appearance import UserAppearance


class UserAppearanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: uuid.UUID) -> UserAppearance | None:
        result = await self._session.execute(
            select(UserAppearance).where(UserAppearance.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def add(self, appearance: UserAppearance) -> None:
        self._session.add(appearance)
        await self._session.flush()
