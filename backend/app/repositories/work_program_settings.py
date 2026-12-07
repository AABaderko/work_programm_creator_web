"""Доступ к глобальным настройкам рабочих программ."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.work_program_settings import WorkProgramSettings

SETTINGS_ID = 1


class WorkProgramSettingsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self) -> WorkProgramSettings | None:
        result = await self._session.execute(
            select(WorkProgramSettings).where(WorkProgramSettings.id == SETTINGS_ID)
        )
        return result.scalar_one_or_none()

    async def save(self, components: list[str]) -> WorkProgramSettings:
        settings = await self.get()
        if settings is None:
            settings = WorkProgramSettings(
                id=SETTINGS_ID,
                practical_components=list(components),
            )
            self._session.add(settings)
        else:
            settings.practical_components = list(components)
        await self._session.commit()
        await self._session.refresh(settings)
        return settings
