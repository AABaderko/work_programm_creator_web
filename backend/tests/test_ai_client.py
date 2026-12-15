"""Тесты лимита одновременных запросов к ИИ-провайдеру."""

from __future__ import annotations

import asyncio
from typing import Any

import app.services.ai_client as ai_client


class _FakeResponse:
    def __init__(self) -> None:
        self.status_code = 200
        self.text = ""

    def json(self) -> dict[str, Any]:
        return {"choices": [{"message": {"content": "ок"}}]}


class _FakeClient:
    active = 0
    peak = 0

    def __init__(self, *_args: object, **_kwargs: object) -> None:
        pass

    async def __aenter__(self) -> _FakeClient:
        _FakeClient.active += 1
        _FakeClient.peak = max(_FakeClient.peak, _FakeClient.active)
        return self

    async def __aexit__(self, *_args: object) -> None:
        _FakeClient.active -= 1

    async def post(self, *_args: object, **_kwargs: object) -> _FakeResponse:
        await asyncio.sleep(0.01)
        return _FakeResponse()


class _FakeHttpx:
    class HTTPError(Exception):
        pass

    @staticmethod
    def Timeout(_value: int) -> object:
        return object()

    AsyncClient = _FakeClient


async def test_concurrent_completions_capped(monkeypatch) -> None:
    """Одновременно к провайдеру уходит не больше запросов, чем разрешает лимит."""
    monkeypatch.setattr(ai_client, "httpx", _FakeHttpx)
    # Размер семафора фиксирован, чтобы тест не зависел от настроек окружения.
    monkeypatch.setattr(ai_client, "_ai_semaphore", asyncio.Semaphore(2))

    await asyncio.gather(
        *(ai_client.complete("http://ai.example", "key", "model", "s", "u") for _ in range(5))
    )

    assert _FakeClient.peak == 2
