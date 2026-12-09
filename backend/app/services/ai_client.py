"""Клиент OpenAI-совместимого API: список моделей и запрос к модели."""

from __future__ import annotations

import httpx

from app.core.config import get_settings
from app.core.exceptions import AppError


class AiRequestError(AppError):
    """Ошибка обмена с OpenAI-совместимым провайдером."""


def _clean_base_url(base_url: str) -> str:
    """Привести базовый URL к виду, к которому добавляются /chat/completions.

    Пользователи часто вставляют полную ссылку на эндпоинт — отрезаем
    известные суффиксы, чтобы не получилось /chat/completions/chat/completions.
    """
    url = base_url.rstrip().rstrip("/")
    for suffix in ("/chat/completions", "/completions", "/models"):
        if url.lower().endswith(suffix):
            url = url[: -len(suffix)].rstrip("/")
    return url


def _auth_headers(api_key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key}"} if api_key.strip() else {}


def _timeout() -> httpx.Timeout:
    return httpx.Timeout(get_settings().ai_request_timeout_seconds)


async def fetch_models(base_url: str, api_key: str) -> list[str]:
    """Идентификаторы моделей с эндпоинта {base_url}/models."""
    url = f"{_clean_base_url(base_url)}/models"
    try:
        async with httpx.AsyncClient(timeout=_timeout()) as client:
            response = await client.get(url, headers=_auth_headers(api_key))
    except httpx.HTTPError as error:
        raise AiRequestError(f"Провайдер ИИ недоступен: {error}") from error
    if response.status_code >= 400:
        raise AiRequestError(
            f"Провайдер ИИ вернул ошибку {response.status_code}: {response.text[:300]}"
        )
    try:
        payload = response.json()
    except ValueError as error:
        raise AiRequestError("Провайдер ИИ вернул не JSON-ответ") from error
    items = payload.get("data", []) if isinstance(payload, dict) else []
    models = [
        str(item.get("id", "")).strip()
        for item in items
        if isinstance(item, dict) and str(item.get("id", "")).strip()
    ]
    if not models:
        raise AiRequestError("Список моделей пуст")
    return sorted(models)


async def complete(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_text: str,
) -> str:
    """Ответ модели на текст: POST {base_url}/chat/completions."""
    url = f"{_clean_base_url(base_url)}/chat/completions"
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0,
    }
    try:
        async with httpx.AsyncClient(timeout=_timeout()) as client:
            response = await client.post(
                url, headers=_auth_headers(api_key), json=body
            )
    except httpx.HTTPError as error:
        raise AiRequestError(f"Провайдер ИИ недоступен: {error}") from error
    if response.status_code >= 400:
        raise AiRequestError(
            f"Провайдер ИИ вернул ошибку {response.status_code}: {response.text[:300]}"
        )
    try:
        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError) as error:
        raise AiRequestError("Неожиданный формат ответа провайдера ИИ") from error
    if not isinstance(content, str) or not content.strip():
        raise AiRequestError("Модель вернула пустой ответ")
    return content
