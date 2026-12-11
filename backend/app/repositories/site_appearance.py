"""Доступ к настройкам внешнего вида сайта."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.site_appearance import SiteAppearance


class SiteAppearanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_singleton(self) -> SiteAppearance | None:
        result = await self._session.execute(
            select(SiteAppearance).order_by(SiteAppearance.id).limit(1)
        )
        return result.scalar_one_or_none()

    async def add(self, appearance: SiteAppearance) -> None:
        self._session.add(appearance)
        await self._session.flush()
