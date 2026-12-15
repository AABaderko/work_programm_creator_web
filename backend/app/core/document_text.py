"""Извлечение текста из файлов примерных программ (docx, doc, pdf).

Разбор выполняет MarkItDown (mammoth для DOCX, pdfminer.six + pdfplumber
для PDF): он сохраняет структуру документа — заголовки, списки, таблицы
в Markdown — и корректно обрабатывает объединённые ячейки таблиц, которые
наивный построчный обход дублирует. Старый формат .doc разбирается по
PDF-превью, которое проект уже строит через LibreOffice.
"""

from __future__ import annotations

import io

from app.core.exceptions import ValidationError

# Ограничение текста перед отправкой в ИИ, чтобы не раздувать запрос.
MAX_TEXT_LENGTH = 400_000

_NO_TEXT_MESSAGE = (
    "В файле не найдено текста: вероятно, это скан или фото страниц. "
    "Загрузите текстовую версию документа (DOCX или PDF с текстовым слоем)."
)


def _truncate(text: str) -> str:
    return text[:MAX_TEXT_LENGTH]


def _convert(content: bytes, extension: str) -> str:
    """MarkItDown: байты документа в Markdown с сохранением структуры."""
    from markitdown import MarkItDown

    result = MarkItDown().convert_stream(
        io.BytesIO(content),
        file_extension=extension,
    )
    return result.text_content or ""


def _extract_docx(content: bytes) -> str:
    """Разметка DOCX: заголовки, списки и таблицы как в документе."""
    return _convert(content, "docx")


def _extract_pdf(content: bytes) -> str:
    """Текст всех страниц PDF."""
    return _convert(content, "pdf")


def extract_text(file_name: str, content: bytes, *, preview_pdf: bytes | None = None) -> str:
    """Текст документа для отправки в ИИ.

    DOCX и PDF разбираются напрямую; старый формат .doc разбирается по
    PDF-превью, которое проект уже строит через LibreOffice.
    """
    lowered = file_name.lower()
    if preview_pdf is not None and lowered.endswith(".doc"):
        text = _extract_pdf(preview_pdf)
    elif lowered.endswith(".docx") or "wordprocessingml" in lowered:
        text = _extract_docx(content)
    elif lowered.endswith(".pdf") or "pdf" in lowered:
        text = _extract_pdf(content)
    elif preview_pdf is not None:
        text = _extract_pdf(preview_pdf)
    else:
        raise ValidationError("Не удалось прочитать документ: поддерживаются .doc, .docx и .pdf")
    text = _truncate(text)
    if not text.strip():
        raise ValidationError(_NO_TEXT_MESSAGE)
    return text
