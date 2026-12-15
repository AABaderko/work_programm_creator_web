"""Тесты подготовки DOCX перед сохранением."""

from __future__ import annotations

import asyncio
import io
import zipfile

from app.core.exceptions import AppError
from app.services.pdf_converter import LibreOfficePdfConverter, _strip_update_fields


def _docx_with_settings(settings: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", "<w:document/>")
        archive.writestr("word/settings.xml", settings)
    return buffer.getvalue()


def _settings(content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        return archive.read("word/settings.xml").decode("utf-8")


def test_strip_update_fields_removes_word_prompt_flag() -> None:
    settings = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:zoom w:percent="100"/>'
        '<w:updateFields w:val="true"/>'
        "</w:settings>"
    )
    result = _strip_update_fields(_docx_with_settings(settings))
    assert "updateFields" not in _settings(result)


def test_strip_update_fields_keeps_document_without_flag() -> None:
    settings = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:zoom w:percent="100"/>'
        "</w:settings>"
    )
    content = _docx_with_settings(settings)
    assert _strip_update_fields(content) == content


class _FakeProcess:
    def kill(self) -> None:
        return None

    async def wait(self) -> int:
        return 0


async def test_prepare_limits_parallel_libreoffice_runs(monkeypatch) -> None:
    """Одновременно выполняется не больше конвертаций, чем разрешает лимит."""
    converter = LibreOfficePdfConverter(concurrency=2)
    state = {"active": 0, "peak": 0}

    async def fake_subprocess_exec(*_args: object, **_kwargs: object) -> _FakeProcess:
        return _FakeProcess()

    async def fake_run_uno_export(
        _self: LibreOfficePdfConverter,
        _source: object,
        _pdf_path: object,
        _docx_path: object,
        _port: object,
    ) -> None:
        state["active"] += 1
        state["peak"] = max(state["peak"], state["active"])
        await asyncio.sleep(0.01)
        state["active"] -= 1

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_subprocess_exec)
    monkeypatch.setattr(LibreOfficePdfConverter, "_run_uno_export", fake_run_uno_export)

    results = await asyncio.gather(
        *(converter.prepare(b"docx") for _ in range(5)),
        return_exceptions=True,
    )

    assert state["peak"] == 2
    # Файлы FakeProcess не создаёт — все вызовы падают доменной ошибкой,
    # но semaphore при этом отрабатывает (пик не превышен).
    assert all(isinstance(result, AppError) for result in results)
