# mypy: ignore-errors
"""Экспорт DOCX в PDF через UNO-мост LibreOffice.

Запускается системным Python с установленным `python3-uno` (внутри Docker-образа),
а не Python-окружением приложения: модуль `uno` доступен только системному
интерпретатору. Перед экспортом обновляет текстовые поля и содержание — так в
PDF попадают актуальные номера страниц.
"""

from __future__ import annotations

import argparse
import sys
import time

import uno
from com.sun.star.beans import PropertyValue


def _properties(**values: object) -> tuple[PropertyValue, ...]:
    result = []
    for name, value in values.items():
        prop = PropertyValue()
        prop.Name = name
        prop.Value = value
        result.append(prop)
    return tuple(result)


def connect(host: str, port: int, timeout: float):
    local_context = uno.getComponentContext()
    resolver = local_context.ServiceManager.createInstanceWithContext(
        "com.sun.star.bridge.UnoUrlResolver", local_context
    )
    url = f"uno:socket,host={host},port={port};urp;StarOffice.ComponentContext"
    deadline = time.monotonic() + timeout
    while True:
        try:
            return resolver.resolve(url)
        except Exception:  # noqa: BLE001 — мост может поднять любой UNO-тип ошибки
            if time.monotonic() > deadline:
                raise
            time.sleep(0.25)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--pdf-output", required=True)
    parser.add_argument("--docx-output", required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--connect-timeout", type=float, default=30.0)
    args = parser.parse_args()

    context = connect(args.host, args.port, args.connect_timeout)
    desktop = context.ServiceManager.createInstanceWithContext(
        "com.sun.star.frame.Desktop", context
    )
    document = desktop.loadComponentFromURL(
        uno.systemPathToFileUrl(args.input), "_blank", 0, _properties(Hidden=True)
    )
    try:
        # Обновляем содержание дважды: после первой вставки содержания
        # последующие разделы могут съехать на страницу — второй проход
        # стабилизирует номера.
        for _ in range(2):
            indexes = document.getDocumentIndexes()
            for index_number in range(indexes.Count):
                indexes.getByIndex(index_number).update()
            document.refresh()
        document.storeToURL(
            uno.systemPathToFileUrl(args.docx_output),
            _properties(FilterName="Office Open XML Text", Overwrite=True),
        )
        document.storeToURL(
            uno.systemPathToFileUrl(args.pdf_output),
            _properties(FilterName="writer_pdf_Export", Overwrite=True),
        )
    finally:
        document.close(False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
