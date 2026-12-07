"""Контракт хранилища файлов.

Реализация не зависит от домена: одним и тем же интерфейсом могут пользоваться
учебные планы, шаблоны и любые другие ресурсы с загружаемыми файлами.
"""

from __future__ import annotations

from typing import Protocol


class FileStorage(Protocol):
    """Асинхронное хранилище байтов по ключу."""

    async def save(self, content: bytes, suffix: str = "") -> str:
        """Сохранить содержимое и вернуть ключ, по которому его можно прочитать."""
        ...

    async def read(self, key: str) -> bytes:
        """Прочитать содержимое по ключу."""
        ...

    async def delete(self, key: str) -> None:
        """Удалить содержимое по ключу."""
        ...
