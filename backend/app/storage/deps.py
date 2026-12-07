"""Зависимости хранилища файлов."""

from __future__ import annotations

from functools import lru_cache

from app.core.config import get_settings
from app.storage.local import LocalFileStorage


@lru_cache(maxsize=1)
def get_file_storage() -> LocalFileStorage:
    """Один экземпляр хранилища на процесс."""
    return LocalFileStorage(get_settings().storage_dir)
