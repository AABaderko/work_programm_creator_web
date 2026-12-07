"""Тесты подготовки DOCX перед сохранением."""

from __future__ import annotations

import io
import zipfile

from app.services.pdf_converter import _strip_update_fields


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
