"""Извлечение текста из файлов примерных программ (docx, doc, pdf)."""

from __future__ import annotations

import io

from app.core.exceptions import ValidationError

# Ограничение текста перед отправкой в ИИ, чтобы не раздувать запрос.
MAX_TEXT_LENGTH = 400_000


def _truncate(text: str) -> str:
    return text[:MAX_TEXT_LENGTH]


def _extract_docx(content: bytes) -> str:
    """Абзацы и таблицы DOCX в порядке следования в документе."""
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    document = Document(io.BytesIO(content))
    lines: list[str] = []
    body = document.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            text = Paragraph(child, document).text.strip()
            if text:
                lines.append(text)
        elif child.tag == qn("w:tbl"):
            table = Table(child, document)
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                joined = " | ".join(cell for cell in cells if cell)
                if joined:
                    lines.append(joined)
    return _truncate("\n".join(lines))


def _extract_pdf(content: bytes) -> str:
    """Текст всех страниц PDF."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(content))
    lines: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        if text.strip():
            lines.append(text.strip())
    return _truncate("\n".join(lines))


def extract_text(
    file_name: str, content: bytes, *, preview_pdf: bytes | None = None
) -> str:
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
        raise ValidationError(
            "Не удалось прочитать документ: поддерживаются .doc, .docx и .pdf"
        )
    if not text.strip():
        raise ValidationError("В документе не найдено текста для обработки ИИ")
    return text
