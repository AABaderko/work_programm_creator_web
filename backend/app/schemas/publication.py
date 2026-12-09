"""Справочник изданий: запросы и ответы API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import UUID4, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.bibliography import build_reference
from app.schemas.common import Page

PublicationKind = Literal["book", "article", "electronic", "normative"]
PublicationLanguage = Literal["ru", "foreign"]

_TEXT_FIELDS = (
    "title",
    "authors",
    "title_info",
    "responsibility",
    "edition_info",
    "place",
    "publisher",
    "pages",
    "physical_info",
    "series",
    "series_issn",
    "notes",
    "isbn",
    "container_title",
    "issue",
    "url",
)


class PublicationBase(BaseModel):
    """Поля источника: области описания по ГОСТ Р 7.0.100-2018."""

    kind: PublicationKind
    language: PublicationLanguage = "ru"
    title: str = Field(min_length=1, max_length=500)
    authors: str = Field(default="", max_length=300)
    title_info: str = Field(default="", max_length=300)
    responsibility: str = Field(default="", max_length=300)
    edition_info: str = Field(default="", max_length=200)
    place: str = Field(default="", max_length=200)
    publisher: str = Field(default="", max_length=200)
    year: int | None = Field(default=None, ge=1000, le=2100)
    pages: str = Field(default="", max_length=50)
    physical_info: str = Field(default="", max_length=200)
    series: str = Field(default="", max_length=300)
    series_issn: str = Field(default="", max_length=20)
    notes: str = Field(default="", max_length=500)
    isbn: str = Field(default="", max_length=30)
    container_title: str = Field(default="", max_length=500)
    issue: str = Field(default="", max_length=50)
    url: str = Field(default="", max_length=500)

    model_config = ConfigDict(from_attributes=True)

    @field_validator(*_TEXT_FIELDS)
    @classmethod
    def normalize_text(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def validate_access_fields(self) -> PublicationBase:
        """URL обязателен для электронных ресурсов; дата обращения хранится в программе."""
        if self.kind == "electronic" and not self.url:
            raise ValueError("Для электронного ресурса укажите URL")
        return self


class PublicationCreate(PublicationBase):
    """Запрос на добавление источника в справочник."""


class PublicationUpdate(BaseModel):
    """Запрос на изменение источника: все поля опциональны."""

    kind: PublicationKind | None = None
    language: PublicationLanguage | None = None
    title: str | None = Field(default=None, min_length=1, max_length=500)
    authors: str | None = Field(default=None, max_length=300)
    title_info: str | None = Field(default=None, max_length=300)
    responsibility: str | None = Field(default=None, max_length=300)
    edition_info: str | None = Field(default=None, max_length=200)
    place: str | None = Field(default=None, max_length=200)
    publisher: str | None = Field(default=None, max_length=200)
    year: int | None = Field(default=None, ge=1000, le=2100)
    pages: str | None = Field(default=None, max_length=50)
    physical_info: str | None = Field(default=None, max_length=200)
    series: str | None = Field(default=None, max_length=300)
    series_issn: str | None = Field(default=None, max_length=20)
    notes: str | None = Field(default=None, max_length=500)
    isbn: str | None = Field(default=None, max_length=30)
    container_title: str | None = Field(default=None, max_length=500)
    issue: str | None = Field(default=None, max_length=50)
    url: str | None = Field(default=None, max_length=500)

    @field_validator(*_TEXT_FIELDS)
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class PublicationRead(BaseModel):
    """Источник справочника с готовой строкой ссылки."""

    id: UUID4
    kind: PublicationKind
    language: PublicationLanguage
    title: str
    authors: str
    title_info: str
    responsibility: str
    edition_info: str
    place: str
    publisher: str
    year: int | None
    pages: str
    physical_info: str
    series: str
    series_issn: str
    notes: str
    isbn: str
    container_title: str
    issue: str
    url: str
    created_by_id: UUID4 | None
    created_at: datetime
    updated_at: datetime
    reference: str = ""

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="after")
    def fill_reference(self) -> PublicationRead:
        self.reference = build_reference(self)
        return self


class PublicationList(Page[PublicationRead]):
    model_config = ConfigDict(from_attributes=True)
