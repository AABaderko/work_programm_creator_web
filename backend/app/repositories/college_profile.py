"""Доступ к профилю образовательной организации."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.college_profile import CollegeProfile


class CollegeProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_singleton(self) -> CollegeProfile | None:
        result = await self._session.execute(
            select(CollegeProfile).order_by(CollegeProfile.id).limit(1)
        )
        return result.scalar_one_or_none()

    async def add(self, profile: CollegeProfile) -> None:
        self._session.add(profile)
        await self._session.flush()
