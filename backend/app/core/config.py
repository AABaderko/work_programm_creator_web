from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения. Все значения берутся из окружения / .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    project_name: str = "Work Program Creator"
    environment: str = "local"
    debug: bool = False

    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+asyncpg://app:app@db:5432/app"

    # Относительный путь работает и локально (от каталога backend), и в контейнере (/app).
    storage_dir: Path = Path("storage")

    # DOCX-шаблон рабочей программы. Локально путь от каталога backend,
    # в контейнере переопределяется переменной окружения.
    work_program_template_path: Path = Path("../docs/templates/work-plan-template.docx")
    ktp_template_path: Path = Path("../docs/templates/ktp-template.docx")
    pdf_converter: Literal["libreoffice"] = "libreoffice"
    libreoffice_bin: str = "soffice"
    # Системный Python с модулем uno (python3-uno в Debian, /usr/bin/python3).
    libreoffice_uno_python: str = "/usr/bin/python3"
    pdf_conversion_timeout_seconds: int = 120
    # Максимум одновременных конвертаций DOCX->PDF: каждая запускает отдельный
    # headless LibreOffice (~0.5 ГБ RAM), поэтому параллелизм ограничен.
    pdf_conversion_concurrency: int = 3
    # Таймаут запроса к OpenAI-совместимому ИИ при обработке примерных программ.
    ai_request_timeout_seconds: int = 600
    # Максимум одновременных запросов к ИИ-провайдеру (один может идти до 10 минут).
    ai_request_concurrency: int = 3

    secret_key: str = "local-development-secret-change-me-please"
    access_token_lifetime_seconds: int = 86_400

    cors_origins: Annotated[list[str], NoDecode] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    admin_login: str = "admin"
    admin_email: str = "admin@example.com"
    admin_password: str = "admin12345"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_local(self) -> bool:
        return self.environment in {"local", "development", "test"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Кэшированный экземпляр настроек (один на процесс)."""
    return Settings()
