"""Схемы настроек OpenAI-совместимого ИИ."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AiSettingsRead(BaseModel):
    """Текущие настройки ИИ. Ключ не возвращается целиком."""

    base_url: str
    model: str
    has_api_key: bool
    # Подсказка вида «••••abcd» для проверки, какой ключ сохранён.
    api_key_hint: str | None
    # Умеет ли модель принимать response_format (проверяется при смене модели).
    supports_response_format: bool | None = None
    updated_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class AiSettingsUpdate(BaseModel):
    """Частичное обновление настроек ИИ.

    `api_key` — задать новый ключ; None или пустая строка означает
    «оставить прежний».
    """

    base_url: str | None = Field(default=None, max_length=500)
    api_key: str | None = Field(default=None, max_length=500)
    model: str | None = Field(default=None, max_length=200)

    model_config = ConfigDict(from_attributes=True)


class AiModelRead(BaseModel):
    """Модель, доступная у OpenAI-совместимого провайдера."""

    id: str

    model_config = ConfigDict(from_attributes=True)


class AiProviderRequest(BaseModel):
    """Запрос к провайдеру со значениями из формы.

    Поля необязательны: если не заданы — используются сохранённые настройки.
    Это позволяет проверить ссылку, ключ и модель до сохранения.
    """

    base_url: str | None = Field(default=None, max_length=500)
    api_key: str | None = Field(default=None, max_length=500)
    model: str | None = Field(default=None, max_length=200)

    model_config = ConfigDict(from_attributes=True)


class AiTestRead(BaseModel):
    """Результат проверки связи с провайдером ИИ."""

    ok: bool
    model: str
    # Ответ модели, усечённый до короткой фразы.
    reply: str

    model_config = ConfigDict(from_attributes=True)
