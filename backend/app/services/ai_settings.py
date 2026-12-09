"""Сервис настроек OpenAI-совместимого ИИ."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_settings import AiSettings
from app.repositories.ai_settings import AiSettingsRepository
from app.schemas.ai_settings import AiSettingsRead, AiSettingsUpdate

KEY_HINT_LENGTH = 4


def api_key_hint(api_key: str) -> str | None:
    if not api_key:
        return None
    return f"••••{api_key[-KEY_HINT_LENGTH:]}" if len(api_key) > KEY_HINT_LENGTH else "••••"


def to_read(settings: AiSettings | None) -> AiSettingsRead:
    if settings is None:
        return AiSettingsRead(
            base_url="",
            model="",
            has_api_key=False,
            api_key_hint=None,
            updated_at=None,
        )
    return AiSettingsRead(
        base_url=settings.base_url,
        model=settings.model,
        has_api_key=bool(settings.api_key),
        api_key_hint=api_key_hint(settings.api_key),
        updated_at=settings.updated_at,
    )


class AiSettingsService:
    def __init__(self, session: AsyncSession) -> None:
        self._settings = AiSettingsRepository(session)

    async def get(self) -> AiSettingsRead:
        return to_read(await self._settings.get())

    async def provider_credentials(self) -> tuple[str, str, str]:
        """Ссылка, ключ и модель провайдера для внутренних запросов (не для API)."""
        settings = await self._settings.get()
        if settings is None:
            return "", "", ""
        return settings.base_url, settings.api_key, settings.model

    async def update(self, payload: AiSettingsUpdate) -> AiSettingsRead:
        saved = await self._settings.save(
            base_url=payload.base_url,
            # None или пустая строка — оставить прежний ключ.
            api_key=payload.api_key if payload.api_key else None,
            model=payload.model,
        )
        return to_read(saved)
