"""Клиент OpenAI-совместимого API: список моделей и запрос к модели."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.exceptions import AppError


class AiRequestError(AppError):
    """Ошибка обмена с OpenAI-совместимым провайдером."""


_ai_semaphore: asyncio.Semaphore | None = None


def _semaphore() -> asyncio.Semaphore:
    """Общий ограничитель одновременных обращений к ИИ-провайдеру.

    Ответ модели может занимать до 10 минут; без ограничения 10 пользователей
    держат 10 долгих соединений и тарифную нагрузку на провайдера.
    Создаётся лениво — один семафор на процесс.
    """
    global _ai_semaphore
    if _ai_semaphore is None:
        _ai_semaphore = asyncio.Semaphore(get_settings().ai_request_concurrency)
    return _ai_semaphore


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


def _chat_url(base_url: str) -> str:
    return f"{_clean_base_url(base_url)}/chat/completions"


async def _post_chat(base_url: str, api_key: str, body: dict[str, Any]) -> httpx.Response:
    """POST /chat/completions с обработкой сетевых ошибок."""
    try:
        async with (
            _semaphore(),
            httpx.AsyncClient(timeout=_timeout()) as client,
        ):
            return await client.post(_chat_url(base_url), headers=_auth_headers(api_key), json=body)
    except httpx.HTTPError as error:
        raise AiRequestError(f"Провайдер ИИ недоступен: {error}") from error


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
    *,
    response_format_supported: bool = False,
) -> str:
    """Ответ модели на текст: POST {base_url}/chat/completions.

    `response_format_supported` — модель принимает `response_format`
    json_object (флаг проверяется заранее, при смене настроек провайдера).
    """
    body: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0,
    }
    if response_format_supported:
        body["response_format"] = {"type": "json_object"}
    response = await _post_chat(base_url, api_key, body)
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


async def probe_response_format(base_url: str, api_key: str, model: str) -> bool | None:
    """Умеет ли модель принимать response_format json_object.

    Выполняется один раз — при смене провайдера/модели. True — модель
    принимает параметр; False — отклоняет его (4xx); None — проверить
    не удалось (провайдер недоступен или иная ошибка), запросы пойдут
    как обычно, без response_format.
    """
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Ты проверка связи. Верни ровно одно слово: json."},
            {"role": "user", "content": "Верни ровно одно слово: json."},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    try:
        response = await _post_chat(base_url, api_key, body)
    except AiRequestError:
        return None
    if response.status_code < 400:
        return True
    if 400 <= response.status_code < 500:
        return False
    return None
