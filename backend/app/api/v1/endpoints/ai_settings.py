"""Настройки OpenAI-совместимого ИИ (только для управления программами)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import AiSettingsServiceDep, require_permission
from app.core.exceptions import ValidationError
from app.core.permissions import Permission
from app.schemas.ai_settings import (
    AiModelRead,
    AiProviderRequest,
    AiSettingsRead,
    AiSettingsUpdate,
    AiTestRead,
)
from app.services import ai_client
from app.services.ai_client import AiRequestError

router = APIRouter(
    prefix="/settings/ai",
    tags=["ai-settings"],
    dependencies=[Depends(require_permission(Permission.AI_MANAGE))],
)


@router.get(
    "",
    response_model=AiSettingsRead,
    summary="Текущие настройки ИИ",
)
async def get_ai_settings(service: AiSettingsServiceDep) -> AiSettingsRead:
    return await service.get()


@router.put(
    "",
    response_model=AiSettingsRead,
    summary="Изменить настройки ИИ",
)
async def update_ai_settings(
    payload: AiSettingsUpdate,
    service: AiSettingsServiceDep,
) -> AiSettingsRead:
    return await service.update(payload)


@router.post(
    "/models",
    response_model=list[AiModelRead],
    summary="Модели провайдера: по значениям из формы или по сохранённым настройкам",
)
async def list_ai_models(
    service: AiSettingsServiceDep,
    payload: AiProviderRequest | None = None,
) -> list[AiModelRead]:
    """Ссылка и ключ можно проверить до сохранения: пустые поля означают «сохранённые»."""
    base_url, api_key, _ = await service.provider_credentials()
    if payload is not None:
        if payload.base_url:
            base_url = payload.base_url
        if payload.api_key:
            api_key = payload.api_key
    models = await ai_client.fetch_models(base_url, api_key)
    return [AiModelRead(id=model_id) for model_id in models]


AI_TEST_SYSTEM_PROMPT = "Ты проверка связи. Отвечай ровно одним коротким словом."
AI_TEST_USER_PROMPT = "Ответь одним словом: работает?"
AI_TEST_REPLY_LIMIT = 200


def _provider_values(
    payload: AiProviderRequest | None, base_url: str, api_key: str, model: str
) -> tuple[str, str, str]:
    if payload is not None:
        if payload.base_url:
            base_url = payload.base_url
        if payload.api_key:
            api_key = payload.api_key
        if payload.model:
            model = payload.model
    return base_url, api_key, model


@router.post(
    "/test",
    response_model=AiTestRead,
    summary="Проверить связь с провайдером ИИ коротким запросом",
)
async def test_ai(
    service: AiSettingsServiceDep,
    payload: AiProviderRequest | None = None,
) -> AiTestRead:
    """Отправляет модели короткий тестовый запрос и возвращает её ответ."""
    base_url, api_key, model = await service.provider_credentials()
    base_url, api_key, model = _provider_values(payload, base_url, api_key, model)
    if not base_url or not model:
        raise ValidationError("Укажите ссылку на API и модель")
    try:
        reply = await ai_client.complete(
            base_url, api_key, model, AI_TEST_SYSTEM_PROMPT, AI_TEST_USER_PROMPT
        )
    except AiRequestError as error:
        raise ValidationError(f"Проверка не прошла: {error}") from error
    return AiTestRead(ok=True, model=model, reply=reply.strip()[:AI_TEST_REPLY_LIMIT])
