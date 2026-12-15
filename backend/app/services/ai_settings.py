"""Сервис настроек OpenAI-совместимого ИИ."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_settings import AiSettings
from app.repositories.ai_settings import AiSettingsRepository
from app.schemas.ai_settings import AiSettingsRead, AiSettingsUpdate
from app.services import ai_client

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
            supports_response_format=None,
            updated_at=None,
        )
    return AiSettingsRead(
        base_url=settings.base_url,
        model=settings.model,
        has_api_key=bool(settings.api_key),
        api_key_hint=api_key_hint(settings.api_key),
        supports_response_format=settings.supports_response_format,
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
        """Сохранить настройки и при смене провайдера/модели проверить response_format.

        Проверка выполняется только тогда, когда изменилась ссылка или модель
        (возможности зависят от провайдера и модели, а не от ключа) либо
        настройки настраиваются впервые. Если провайдер недоступен для
        проверки, флаг остаётся непроверенным (None) и запросы идут как обычно.
        """
        existing = await self._settings.get()
        old_base = existing.base_url if existing is not None else ""
        old_model = existing.model if existing is not None else ""
        new_base = payload.base_url if payload.base_url is not None else old_base
        new_model = payload.model if payload.model is not None else old_model
        new_key = (
            payload.api_key
            if payload.api_key
            else (existing.api_key if existing is not None else "")
        )
        changed = existing is None or new_base.strip() != old_base or new_model.strip() != old_model
        if changed and new_base.strip() and new_model.strip():
            probe = await ai_client.probe_response_format(new_base, new_key, new_model)
            saved = await self._settings.save(
                base_url=payload.base_url,
                api_key=payload.api_key if payload.api_key else None,
                model=payload.model,
                supports_response_format=probe,
                reset_response_format=True,
            )
            return to_read(saved)
        saved = await self._settings.save(
            base_url=payload.base_url,
            api_key=payload.api_key if payload.api_key else None,
            model=payload.model,
        )
        return to_read(saved)
