"""Сервис глобальных настроек практической подготовки."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.practical_components import DEFAULT_PRACTICAL_COMPONENTS, HOUR_COMPONENT_CODES
from app.models.work_program_settings import WorkProgramSettings
from app.repositories.work_program_settings import WorkProgramSettingsRepository
from app.schemas.work_program import PracticalSettingsRead


class WorkProgramSettingsService:
    def __init__(self, session: AsyncSession) -> None:
        self._settings = WorkProgramSettingsRepository(session)

    def to_read(self, settings: WorkProgramSettings | None) -> PracticalSettingsRead:
        if settings is None:
            return PracticalSettingsRead(
                practical_components=list(DEFAULT_PRACTICAL_COMPONENTS),
                updated_at=None,
            )
        return PracticalSettingsRead(
            practical_components=[
                code for code in HOUR_COMPONENT_CODES if code in set(settings.practical_components)
            ],
            updated_at=settings.updated_at,
        )

    async def get(self) -> PracticalSettingsRead:
        return self.to_read(await self._settings.get())

    async def update(self, components: list[str]) -> PracticalSettingsRead:
        settings = await self._settings.save(components)
        return self.to_read(settings)
