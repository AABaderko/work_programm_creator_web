"""Заменяемый конвертер DOCX: обновление полей и экспорт DOCX/PDF.

Конкретная реализация (сейчас LibreOffice) спрятана за протоколом, чтобы позже
добавить OnlyOffice или другой движок, не меняя сервис генерации.

Реализация LibreOffice поднимает headless-слушатель и через UNO-мост
(`python3-uno`) открывает документ, обновляет поля и содержание (номера страниц
в оглавлении), сохраняет обновлённый DOCX и экспортирует PDF. Простой
`--convert-to pdf` не пересчитывает содержание, поэтому используется именно UNO.
"""

from __future__ import annotations

import asyncio
import re
import socket
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from app.core.exceptions import AppError

_LO_EXPORT_SCRIPT = Path(__file__).with_name("lo_export_pdf.py")
_UPDATE_FIELDS_RE = re.compile(r"<w:updateFields\b[^>]*/>")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def _strip_update_fields(content: bytes) -> bytes:
    """Убрать флаг автообновления полей, чтобы Word не спрашивал подтверждение.

    Содержание к этому моменту уже пересчитано LibreOffice и сохранено вместе
    с актуальными номерами страниц, поэтому повторное обновление при открытии
    не требуется.
    """
    with ZipFile(BytesIO(content)) as source:
        parts = [(info, source.read(info.filename)) for info in source.infolist()]

    changed = False
    normalized: list[tuple[ZipInfo, bytes]] = []
    for info, raw in parts:
        if info.filename == "word/settings.xml":
            text = raw.decode("utf-8")
            updated = _UPDATE_FIELDS_RE.sub("", text)
            if updated != text:
                raw = updated.encode("utf-8")
                changed = True
        normalized.append((info, raw))

    if not changed:
        return content

    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as target:
        for info, raw in normalized:
            target.writestr(info, raw)
    return output.getvalue()


@dataclass(frozen=True, slots=True)
class PreparedDocument:
    """DOCX с пересчитанным содержанием и готовый PDF."""

    docx: bytes
    pdf: bytes


class PdfConverter(Protocol):
    """Обновляет поля DOCX и преобразует документ в PDF."""

    async def prepare(
        self, docx_content: bytes, *, file_name: str = "work-program.docx"
    ) -> PreparedDocument:
        """Вернуть DOCX с обновлёнными полями и PDF-байты."""
        ...


class LibreOfficePdfConverter:
    """Конвертация через headless LibreOffice с обновлением содержания."""

    def __init__(
        self,
        binary: str = "soffice",
        timeout_seconds: int = 120,
        uno_python: str = "/usr/bin/python3",
        concurrency: int = 3,
    ) -> None:
        self._binary = binary
        self._timeout_seconds = timeout_seconds
        self._uno_python = uno_python
        # Каждая конвертация поднимает собственный headless LibreOffice,
        # поэтому число одновременных конвертаций ограничено семафором:
        # без этого пик экспорта может съесть память сервера.
        self._limiter = asyncio.Semaphore(concurrency)

    async def prepare(
        self, docx_content: bytes, *, file_name: str = "work-program.docx"
    ) -> PreparedDocument:
        # Семафор берём до запуска soffice, чтобы лишние процессы LibreOffice
        # не порождались даже на время ожидания.
        async with self._limiter:
            with TemporaryDirectory(prefix="wpc-pdf-") as temporary:
                workdir = Path(temporary)
                source = workdir / Path(file_name).name
                await asyncio.to_thread(source.write_bytes, docx_content)

                docx_path = workdir / f"{source.stem}-updated.docx"
                pdf_path = workdir / f"{source.stem}.pdf"
                port = _free_port()
                soffice = await asyncio.create_subprocess_exec(
                    self._binary,
                    "--headless",
                    "--invisible",
                    "--nologo",
                    "--nodefault",
                    "--norestore",
                    "--nolockcheck",
                    f"-env:UserInstallation=file://{workdir / 'profile'}".replace("\\", "/"),
                    f"--accept=socket,host=127.0.0.1,port={port};urp;",
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                    stdin=asyncio.subprocess.DEVNULL,
                )
                try:
                    await self._run_uno_export(source, pdf_path, docx_path, port)
                finally:
                    soffice.kill()
                    await soffice.wait()

                if not docx_path.exists() or not pdf_path.exists():
                    raise AppError("LibreOffice не создал DOCX/PDF-файлы")
                docx = await asyncio.to_thread(docx_path.read_bytes)
                pdf = await asyncio.to_thread(pdf_path.read_bytes)
                return PreparedDocument(docx=_strip_update_fields(docx), pdf=pdf)

    async def _run_uno_export(
        self, source: Path, pdf_path: Path, docx_path: Path, port: int
    ) -> None:
        process = await asyncio.create_subprocess_exec(
            self._uno_python,
            str(_LO_EXPORT_SCRIPT),
            "--input",
            str(source),
            "--pdf-output",
            str(pdf_path),
            "--docx-output",
            str(docx_path),
            "--port",
            str(port),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=self._timeout_seconds
            )
        except TimeoutError:
            process.kill()
            await process.communicate()
            raise AppError("Превышено время подготовки DOCX/PDF") from None

        if process.returncode != 0:
            message = stderr.decode("utf-8", errors="replace").strip()
            raise AppError(f"Не удалось подготовить DOCX/PDF: {message[:300]}")
