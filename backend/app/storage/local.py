"""Хранилище файлов на локальном диске."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path


class LocalFileStorage:
    """Хранит файлы в одном каталоге под сгенерированными ключами.

    Ключ всегда создаётся самим хранилищем; пользовательские имена файлов
    используются только как metadata и никогда не становятся путями.
    """

    def __init__(self, root: Path) -> None:
        self._root = root

    @property
    def root(self) -> Path:
        return self._root

    async def save(self, content: bytes, suffix: str = "") -> str:
        key = f"{uuid.uuid4().hex}{suffix}"
        path = self._resolve(key)
        await asyncio.to_thread(self._write, path, content)
        return key

    async def read(self, key: str) -> bytes:
        return await asyncio.to_thread(self._read, self._resolve(key))

    async def delete(self, key: str) -> None:
        await asyncio.to_thread(self._resolve(key).unlink, missing_ok=True)

    def _resolve(self, key: str) -> Path:
        if not key or Path(key).name != key:
            raise ValueError("Некорректный ключ файла")
        return self._root / key

    @staticmethod
    def _write(path: Path, content: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    @staticmethod
    def _read(path: Path) -> bytes:
        return path.read_bytes()
