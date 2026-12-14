"""Обратная связь: схемы запросов и ответов API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import Page, UserShortRead

FeedbackType = Literal["question", "error", "suggestion"]
FeedbackStatus = Literal["new", "answered"]


class FeedbackCreate(BaseModel):
    """Новое обращение пользователя.

    `page_url`, `page_title` и `error_details` заполняет автоформа на клиенте;
    пользователь может изменить тип обращения и текст сообщения.
    """

    type: FeedbackType = "question"
    page_url: str = Field(default="", max_length=1000)
    page_title: str = Field(default="", max_length=300)
    message: str = Field(max_length=5000)
    error_details: str = Field(default="", max_length=10000)

    @field_validator("page_url")
    @classmethod
    def validate_page_url(cls, value: str) -> str:
        text = value.strip()
        if text and (not text.startswith("/") or text.startswith("//")):
            raise ValueError("Адрес страницы должен быть внутренним путём, начинающимся с /")
        return text

    @field_validator("page_title", "error_details")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        text = value.strip()
        if len(text) < 10:
            raise ValueError("Опишите обращение подробнее (минимум 10 символов)")
        return text


class FeedbackReplyCreate(BaseModel):
    """Ответ администратора на обращение."""

    reply: str = Field(max_length=5000)

    @field_validator("reply")
    @classmethod
    def validate_reply(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("Введите текст ответа")
        return text


class FeedbackRead(BaseModel):
    """Обращение с автором и ответом администратора."""

    id: UUID4
    type: FeedbackType
    page_url: str
    page_title: str
    message: str
    error_details: str
    status: FeedbackStatus
    admin_reply: str
    replied_at: datetime | None
    user_read_at: datetime | None
    created_at: datetime
    updated_at: datetime
    user: UserShortRead
    replied_by: UserShortRead | None

    model_config = ConfigDict(from_attributes=True)


class FeedbackList(Page[FeedbackRead]):
    model_config = ConfigDict(from_attributes=True)


class FeedbackUnreadCount(BaseModel):
    """Количество ответов, которые пользователь ещё не прочитал."""

    count: int
