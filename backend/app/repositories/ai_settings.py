"""Доступ к singleton-настройкам ИИ."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_settings import AiSettings

SETTINGS_ID = 1


class AiSettingsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self) -> AiSettings | None:
        result = await self._session.execute(select(AiSettings).where(AiSettings.id == SETTINGS_ID))
        return result.scalar_one_or_none()

    async def save(
        self,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        supports_response_format: bool | None = None,
        reset_response_format: bool = False,
    ) -> AiSettings:
        """Сохранить настройки.

        `supports_response_format` применяется только вместе с
        `reset_response_format=True` (флаг переопределяется после проверки
        провайдера); без неё прежнее значение сохраняется.
        """
        settings = await self.get()
        if settings is None:
            settings = AiSettings(
                id=SETTINGS_ID,
                base_url="",
                api_key="",
                model="",
                supports_response_format=None,
            )
            self._session.add(settings)
        if base_url is not None:
            settings.base_url = base_url.strip()
        if api_key is not None:
            settings.api_key = api_key.strip()
        if model is not None:
            settings.model = model.strip()
        if reset_response_format:
            settings.supports_response_format = supports_response_format
        await self._session.commit()
        await self._session.refresh(settings)
        return settings
