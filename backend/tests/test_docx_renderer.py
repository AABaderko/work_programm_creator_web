"""Юнит-тесты рендерера DOCX-шаблонов."""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape

from app.core.docx_renderer import DocxTemplateRenderer


def _build_docx(body_xml: str) -> bytes:
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", document)
    return buffer.getvalue()


def _paragraph(text: str) -> str:
    return f'<w:p><w:r><w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def _render_text(docx_content: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(docx_content)) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
    return re.sub(r"<[^>]+>", "", xml)


def _context() -> dict[str, object]:
    return {
        "plan": {"spec_code": "09.02.06", "year_begin": 2026},
        "competencies": [
            {"index": "ОК 1", "code": 1, "name": "Первая"},
            {"index": "ОК 2", "code": 2, "name": "Вторая"},
        ],
    }


def test_scalar_and_inline_loop_without_trailing_comma() -> None:
    template = _build_docx(
        _paragraph("Код: {{plan.spec_code}}, год: {{plan.year_begin}}")
        + _paragraph("{{#competencies}}{{index}}{{^last}}, {{/last}}{{/competencies}}.")
    )
    rendered = _render_text(DocxTemplateRenderer(template).render(_context()))
    assert "Код: 09.02.06, год: 2026" in rendered
    assert "ОК 1, ОК 2." in rendered
    assert "ОК 2," not in rendered
    assert "{{" not in rendered


def test_unknown_field_renders_dash() -> None:
    template = _build_docx(_paragraph("Нет значения: {{plan.missing}}"))
    rendered = _render_text(DocxTemplateRenderer(template).render(_context()))
    assert "Нет значения: —" in rendered


def test_block_inverted_section_kept_when_empty() -> None:
    """Блочная `{{^name}}`: при пустом значении маркеры убираются, блок остаётся."""
    body = (
        _paragraph("{{^editions}}")
        + _paragraph("Дополнительные источники")
        + _paragraph("{{#editions}}")
        + _paragraph("{{value}}")
        + _paragraph("{{/editions}}")
        + _paragraph("{{/editions}}")
    )
    context: dict[str, object] = {"editions": []}
    rendered = _render_text(DocxTemplateRenderer(_build_docx(body)).render(context))
    assert "Дополнительные источники" in rendered
    assert "{{" not in rendered


def test_block_inverted_section_hidden_when_filled() -> None:
    """Блочная `{{^name}}`: при непустом значении блок убирается целиком."""
    body = (
        _paragraph("{{^editions}}")
        + _paragraph("Дополнительные источники")
        + _paragraph("{{#editions}}")
        + _paragraph("{{value}}")
        + _paragraph("{{/editions}}")
        + _paragraph("{{/editions}}")
        + _paragraph("Конец документа.")
    )
    context: dict[str, object] = {"editions": [{"value": "1. Учебник"}]}
    rendered = _render_text(DocxTemplateRenderer(_build_docx(body)).render(context))
    assert "Дополнительные источники" not in rendered
    assert "Учебник" not in rendered
    assert "Конец документа." in rendered
    assert "{{" not in rendered


def test_block_inverted_section_hidden_for_truthy_scalar() -> None:
    body = _paragraph("{{^flag}}") + _paragraph("Скрытый текст") + _paragraph("{{/flag}}")
    rendered = _render_text(DocxTemplateRenderer(_build_docx(body)).render({"flag": "да"}))
    assert "Скрытый текст" not in rendered


def test_block_scalar_section_kept_once_for_truthy_value() -> None:
    """Блочная секция по булеву флагу: блок рендерится один раз с вложенным циклом."""
    body = (
        _paragraph("{{#has_items}}")
        + _paragraph("Дополнительные источники")
        + _paragraph("{{#items}}")
        + _paragraph("{{value}}")
        + _paragraph("{{/items}}")
        + _paragraph("{{/has_items}}")
    )
    context: dict[str, object] = {"has_items": True, "items": [{"value": "1. Учебник"}]}
    rendered = _render_text(DocxTemplateRenderer(_build_docx(body)).render(context))
    assert "Дополнительные источники" in rendered
    assert "1. Учебник" in rendered
    assert rendered.count("Дополнительные источники") == 1
    assert "{{" not in rendered


def test_block_scalar_section_removed_for_falsy_value() -> None:
    body = (
        _paragraph("{{#has_items}}")
        + _paragraph("Дополнительные источники")
        + _paragraph("{{#items}}")
        + _paragraph("{{value}}")
        + _paragraph("{{/items}}")
        + _paragraph("{{/has_items}}")
        + _paragraph("Конец документа.")
    )
    context: dict[str, object] = {"has_items": False, "items": [{"value": "1. Учебник"}]}
    rendered = _render_text(DocxTemplateRenderer(_build_docx(body)).render(context))
    assert "Дополнительные источники" not in rendered
    assert "Учебник" not in rendered
    assert "Конец документа." in rendered
    assert "{{" not in rendered


def test_table_block_duplicates_rows() -> None:
    row = (
        '<w:tr><w:tc><w:p><w:r><w:t xml:space="preserve">{{index}}</w:t></w:r></w:p>'
        '</w:tc><w:tc><w:p><w:r><w:t xml:space="preserve">{{name}}</w:t></w:r></w:p>'
        "</w:tc></w:tr>"
    )
    body = (
        _paragraph("Компетенции:")
        + _paragraph("{{#competencies}}")
        + f"<w:tbl>{row}</w:tbl>"
        + _paragraph("{{/competencies}}")
        + _paragraph("Конец.")
    )
    rendered = _render_text(DocxTemplateRenderer(_build_docx(body)).render(_context()))
    assert "ОК 1" in rendered and "Первая" in rendered
    assert "ОК 2" in rendered and "Вторая" in rendered
    assert "{{index}}" not in rendered
    # Маркеры-абзацы удаляются, остаётся только содержимое таблицы.
    assert "Компетенции:" in rendered and "Конец." in rendered


def test_placeholder_split_across_runs_is_merged() -> None:
    body = (
        '<w:p><w:r><w:t xml:space="preserve">Код: {{plan.</w:t></w:r>'
        '<w:r><w:t xml:space="preserve">spec_code}}</w:t></w:r></w:p>'
    )
    rendered = _render_text(DocxTemplateRenderer(_build_docx(body)).render(_context()))
    assert "Код: 09.02.06" in rendered


def test_datetime_at_midnight_renders_date_only() -> None:
    template = _build_docx(
        _paragraph("Дата ФГОС: {{plan.fgos_date}}")
        + _paragraph("Сформировано: {{meta.generated_at}}")
    )
    context: dict[str, object] = {
        "plan": {"fgos_date": datetime(2023, 7, 10)},
        "meta": {"generated_at": datetime(2026, 12, 2, 10, 30)},
    }
    rendered = _render_text(DocxTemplateRenderer(template).render(context))
    assert "Дата ФГОС: 10.07.2023" in rendered
    assert "Сформировано: 10:30 02.12.2026" in rendered


def test_capitalize_filter_uppercases_only_first_letter() -> None:
    template = _build_docx(
        _paragraph("{{plan.program_type_genitive|capitalize}}")
        + _paragraph("{{plan.spec_name | capitalize}}")
    )
    context: dict[str, object] = {
        "plan": {
            "program_type_genitive": "специальности",
            "spec_name": "сетевое и системное администрирование",
        }
    }
    rendered = _render_text(DocxTemplateRenderer(template).render(context))
    assert "Специальности" in rendered
    assert "Сетевое и системное администрирование" in rendered


def test_placeholder_tolerates_spaces_after_dot() -> None:
    template = _build_docx(_paragraph("{{plan. program_type_nominative|capitalize}}"))
    context: dict[str, object] = {
        "plan": {"program_type_nominative": "специальность"},
    }
    rendered = _render_text(DocxTemplateRenderer(template).render(context))
    assert "Специальность" in rendered
    assert "{{" not in rendered


def test_table_row_block_repeats_only_content_rows() -> None:
    def row(*cells: str) -> str:
        return (
            "<w:tr>"
            + "".join(
                f'<w:tc><w:p><w:r><w:t xml:space="preserve">{escape(cell)}</w:t></w:r></w:p></w:tc>'
                for cell in cells
            )
            + "</w:tr>"
        )

    table = (
        "<w:tbl>"
        + row("Вид работы", "Часы")
        + row("{{#hours.rows}}")
        + row("{{label}}", "{{hours}}")
        + row("{{/hours.rows}}")
        + "</w:tbl>"
    )
    context: dict[str, object] = {
        "hours": {
            "rows": [
                {"label": "Практика", "hours": 20},
                {"label": "Аттестация", "hours": 6},
            ]
        }
    }
    rendered = _render_text(DocxTemplateRenderer(_build_docx(table)).render(context))
    assert "Практика" in rendered and "20" in rendered
    assert "Аттестация" in rendered and "6" in rendered
    assert "{{#hours.rows}}" not in rendered
    assert "{{/hours.rows}}" not in rendered
    assert "Вид работы" in rendered


def test_table_row_features_merge_cells_and_bold_text() -> None:
    """merge_columns, vmerge и bold_cells применяются к скопированным строкам."""

    def row(*cells: str) -> str:
        return (
            "<w:tr>"
            + "".join(
                f'<w:tc><w:p><w:r><w:t xml:space="preserve">{escape(cell)}</w:t></w:r></w:p></w:tc>'
                for cell in cells
            )
            + "</w:tr>"
        )

    table = (
        "<w:tbl>"
        + row("{{#themes}}")
        + row("{{name}}", "{{content}}", "{{total_hours}}", "{{competencies}}")
        + row("{{/themes}}")
        + "</w:tbl>"
    )
    context: dict[str, object] = {
        "themes": [
            {"name": "Раздел 1", "content": "", "total_hours": 10, "merge_columns": 2},
            {
                "name": "Тема 1.1",
                "content": "Содержание",
                "total_hours": 10,
                "competencies": "ОК 01",
                "vmerge": "restart",
                "bold_cells": [1, 2],
            },
            {
                "name": "",
                "content": "Лекционное занятие",
                "total_hours": 10,
                "competencies": "",
                "vmerge": "continue",
            },
        ]
    }

    with zipfile.ZipFile(io.BytesIO(DocxTemplateRenderer(_build_docx(table)).render(context))) as f:
        xml = f.read("word/document.xml").decode("utf-8")
    root = ET.fromstring(xml)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    body_rows = root.findall(".//w:tr", ns)

    section_cells = body_rows[0].findall("w:tc", ns)
    assert len(section_cells) == 3
    grid_span = section_cells[0].find("w:tcPr/w:gridSpan", ns)
    assert grid_span is not None and grid_span.get(f"{{{ns['w']}}}val") == "2"

    theme_cells = body_rows[1].findall("w:tc", ns)
    restart = theme_cells[0].find("w:tcPr/w:vMerge", ns)
    assert restart is not None and restart.get(f"{{{ns['w']}}}val") == "restart"
    assert theme_cells[-1].find("w:tcPr/w:vMerge", ns) is not None
    content_run = theme_cells[1].find("w:p/w:r/w:rPr/w:b", ns)
    assert content_run is not None

    entry_cells = body_rows[2].findall("w:tc", ns)
    merge = entry_cells[0].find("w:tcPr/w:vMerge", ns)
    assert merge is not None and merge.get(f"{{{ns['w']}}}val") is None
    assert entry_cells[-1].find("w:tcPr/w:vMerge", ns) is not None


def test_table_row_block_keeps_header_before_content_rows() -> None:
    """Строки цикла не должны попадать выше шапки таблицы.

    В реальных DOCX перед w:tr идут w:tblPr и w:tblGrid, из-за чего индекс
    строки среди tr не совпадает с индексом ребёнка таблицы.
    """

    def row(*cells: str) -> str:
        return (
            "<w:tr>"
            + "".join(
                f'<w:tc><w:p><w:r><w:t xml:space="preserve">{escape(cell)}</w:t></w:r></w:p></w:tc>'
                for cell in cells
            )
            + "</w:tr>"
        )

    table = (
        "<w:tbl>"
        "<w:tblPr><w:tblStyle w:val='TableGrid'/></w:tblPr>"
        "<w:tblGrid><w:gridCol/><w:gridCol/></w:tblGrid>"
        + row("Вид работы", "Часы")
        + row("Итого", "84")
        + row("{{#hours.rows}}")
        + row("{{label}}", "{{hours}}")
        + row("{{/hours.rows}}")
        + row("Подпись", "___")
        + "</w:tbl>"
    )
    context: dict[str, object] = {
        "hours": {
            "rows": [
                {"label": "Теория", "hours": 40},
                {"label": "Практика", "hours": 20},
            ]
        }
    }
    docx_content = DocxTemplateRenderer(_build_docx(table)).render(context)
    rendered = _render_text(docx_content)
    assert "Теория" in rendered and "Практика" in rendered

    # Проверяем именно порядок строк: шапка и «Итого» до строк цикла,
    # «Подпись» — после них.
    with zipfile.ZipFile(io.BytesIO(docx_content)) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
    rows = re.findall(r"<w:tr>.*?</w:tr>", xml, re.DOTALL)
    row_texts = [re.sub(r"<[^>]+>", "", row_xml) for row_xml in rows]
    assert row_texts == [
        "Вид работыЧасы",
        "Итого84",
        "Теория40",
        "Практика20",
        "Подпись___",
    ]


def _hours_table(rows: list[tuple[str, str]]) -> str:
    cells = "".join(
        "<w:tr>"
        + f'<w:tc><w:p><w:r><w:t xml:space="preserve">{escape(label)}</w:t></w:r></w:p></w:tc>'
        + f'<w:tc><w:p><w:r><w:t xml:space="preserve">{escape(value)}</w:t></w:r></w:p></w:tc>'
        + "</w:tr>"
        for label, value in rows
    )
    return f"<w:tbl>{cells}</w:tbl>"


def _cell_border_sizes(docx_content: bytes, label: str) -> list[str] | None:
    """Размер обводки первой ячейки строки с указанным текстом (None — обводки нет)."""
    with zipfile.ZipFile(io.BytesIO(docx_content)) as archive:
        xml = archive.read("word/document.xml").decode("utf-8")
    W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    from xml.etree import ElementTree as ET

    root = ET.fromstring(xml)
    for row in root.iter(W + "tr"):
        cells = row.findall(W + "tc")
        if not cells:
            continue
        text = "".join(node.text or "" for node in cells[0].iter(W + "t")).strip()
        if text != label:
            continue
        borders = (
            cells[0].find(W + "tcPr/" + W + "tcBorders")
            if cells[0].find(W + "tcPr") is not None
            else None
        )
        if borders is None:
            return None
        top = borders.find(W + "top")
        return None if top is None else top.get(W + "sz")
    return None


def test_attestation_row_has_bold_label_not_borders() -> None:
    template = _build_docx(
        _hours_table(
            [
                ("Вид учебной работы", "Часы"),
                ("Практические занятия", "20"),
                ("Промежуточная аттестация", "6"),
            ]
        )
    )
    rendered = DocxTemplateRenderer(template).render(_context())
    with zipfile.ZipFile(io.BytesIO(rendered)) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))

    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    for tr in root.iter(ns + "tr"):
        cells = tr.findall(ns + "tc")
        if not cells:
            continue
        text = "".join(node.text or "" for node in cells[0].iter(ns + "t"))
        if "Промежуточная аттестация" in text:
            for tc in cells:
                tc_pr = tc.find(ns + "tcPr")
                borders = None if tc_pr is None else tc_pr.find(ns + "tcBorders")
                assert borders is None
            runs = cells[0].findall(".//" + ns + "r")
            assert any(
                r.find(ns + "rPr") is not None and r.find(ns + "rPr").find(ns + "b") is not None
                for r in runs
            )
            return
    raise AssertionError("attestation row not found")


def test_multiline_value_renders_separate_paragraphs() -> None:
    template = _build_docx(_paragraph("{{codes}}"))
    context: dict[str, object] = {"codes": "ОК 1\nОК 2\nПК 1.1"}
    with zipfile.ZipFile(io.BytesIO(DocxTemplateRenderer(template).render(context))) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))

    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paragraphs = list(root.iter(ns + "p"))
    texts = ["".join(t.text or "" for t in p.iter(ns + "t")) for p in paragraphs]
    assert texts == ["ОК 1", "ОК 2", "ПК 1.1"]

    for p in paragraphs:
        p_pr = p.find(ns + "pPr")
        assert p_pr is not None
        jc = p_pr.find(ns + "jc")
        # Многострочные значения выравниваются по ширине, если шаблон
        # не задал своё выравнивание (умения и знания в DOCX).
        assert jc is not None and jc.get(ns + "val") == "both"
        ind = p_pr.find(ns + "ind")
        assert ind is not None
        assert ind.get(ns + "left") == "0"
        assert ind.get(ns + "firstLine") == "0"
