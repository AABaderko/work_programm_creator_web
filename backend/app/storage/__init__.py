"""Модуль хранения загруженных файлов."""

from app.storage.base import FileStorage
from app.storage.deps import get_file_storage
from app.storage.local import LocalFileStorage

__all__ = ["FileStorage", "LocalFileStorage", "get_file_storage"]
