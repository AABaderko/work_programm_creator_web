"""Минимальный рендерер DOCX-шаблонов с синтаксисом `{{поле}}`.

Поддерживает:
- скалярные плейсхолдеры, включая вложенные пути (`plan.spec_code`);
- повторяемые блоки `{{#items}} … {{/items}}` (маркеры — отдельные абзацы);
- повторяемые строки таблиц, когда маркеры стоят отдельными строками;
- inline-циклы внутри одного абзаца;
- inverted-секцию `{{^last}} … {{/last}}` для разделителей без последнего знака;
- блочную inverted-секцию `{{^name}} … {{/name}}` (маркеры — отдельные абзацы):
  при пустом значении маркеры убираются и блок остаётся, при непустом —
  блок убирается целиком;
- блочную секцию-условие `{{#name}} … {{/name}}` по скалярному значению:
  блок остаётся один раз при истинном значении и убирается при ложном.

Модуль не знает о БД и HTTP: на входе байты DOCX и словарь значений.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from copy import deepcopy
from datetime import date, datetime
from io import BytesIO
from typing import Any
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

W_URI = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MC_URI = "http://schemas.openxmlformats.org/markup-compatibility/2006"
W = f"{{{W_URI}}}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

ET.register_namespace("w", W_URI)
ET.register_namespace("mc", MC_URI)
ET.register_namespace("r", "http://schemas.openxmlformats.org/officeDocument/2006/relationships")
ET.register_namespace(
    "wp", "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
)

_EXTRA_NAMESPACES = {
    "w14": "http://schemas.microsoft.com/office/word/2010/wordml",
    "w15": "http://schemas.microsoft.com/office/word/2012/wordml",
    "w16se": "http://schemas.microsoft.com/office/word/2015/wordml/symex",
    "w16cid": "http://schemas.microsoft.com/office/word/2016/wordml/cid",
    "wp14": "http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing",
}

_SCALAR_RE = re.compile(r"\{\{\s*([A-Za-z_][\w.\s]*?)\s*(?:\|\s*([A-Za-z_]+))?\s*\}\}")
_INLINE_SECTION_RE = re.compile(r"\{\{\^([\w.]+)\}\}(.*?)\{\{/\1\}\}", re.DOTALL)
_INLINE_LOOP_RE = re.compile(r"\{\{#([\w.]+)\}\}(.*?)\{\{/\1\}\}", re.DOTALL)
_OPEN_MARKER_RE = re.compile(r"^\{\{#([\w.]+)\}\}$")
_CLOSE_MARKER_RE = re.compile(r"^\{\{/([\w.]+)\}\}$")
_INVERTED_OPEN_MARKER_RE = re.compile(r"^\{\{\^([\w.]+)\}\}$")


def _paragraph_text(paragraph: ET.Element) -> str:
    return "".join(node.text or "" for node in paragraph.iter(W + "t")).strip()


def _format_value(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Да" if value else "Нет"
    if isinstance(value, datetime):
        # Даты из БД хранятся с нулевым временем — показываем только дату.
        if value.hour == 0 and value.minute == 0 and value.second == 0:
            return value.strftime("%d.%m.%Y")
        return value.strftime("%H:%M %d.%m.%Y")
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    # ElementTree экранирует текст при сериализации — делать это вручную нельзя.
    return str(value)


def _resolve(context: Mapping[str, Any], path: str) -> Any:
    current: Any = context
    for part in path.split("."):
        part = part.strip()
        if isinstance(current, Mapping) and part in current:
            current = current[part]
        elif hasattr(current, part):
            current = getattr(current, part)
        else:
            return None
    return current


def _item_context(context: Mapping[str, Any], item: Any, is_last: bool) -> dict[str, Any]:
    result = dict(context)
    if isinstance(item, Mapping):
        result.update(item)
    elif hasattr(item, "model_dump"):
        result.update(item.model_dump())
    else:
        result["value"] = item
    result["last"] = is_last
    return result


def _render_sections(text: str, context: Mapping[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        value = _resolve(context, match.group(1))
        return "" if bool(value) else _render_scalars(match.group(2), context)

    return _INLINE_SECTION_RE.sub(replace, text)


def _render_scalars(text: str, context: Mapping[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        value = _format_value(_resolve(context, match.group(1)))
        return _apply_filter(value, match.group(2))

    return _SCALAR_RE.sub(replace, text)


def _apply_filter(value: str, filter_name: str | None) -> str:
    """Применить необязательный фильтр к подставленному значению."""
    if filter_name == "capitalize":
        # str.capitalize() привёл бы остаток слова к нижнему регистру,
        # поэтому поднимаем только первый символ.
        return value[:1].upper() + value[1:]
    return value


def _render_inline(text: str, context: Mapping[str, Any]) -> str:
    def replace_loop(match: re.Match[str]) -> str:
        items = _resolve(context, match.group(1))
        if not isinstance(items, (list, tuple)):
            return ""
        parts: list[str] = []
        for index, item in enumerate(items):
            item_context = _item_context(context, item, index == len(items) - 1)
            # Рекурсивно рендерим тело цикла: вложенные циклы, inverted-секции
            # и скаляры работают в контексте текущего элемента.
            parts.append(_render_inline(match.group(2), item_context))
        return "".join(parts)

    text = _INLINE_LOOP_RE.sub(replace_loop, text)
    text = _render_sections(text, context)
    return _render_scalars(text, context)


def _set_run_text_preserving_breaks(run: ET.Element, text: str) -> None:
    """Заменяет содержимое run, превращая \n в <w:br/>."""
    for child in list(run):
        if child.tag in (W + "t", W + "br", W + "cr"):
            run.remove(child)
    parts = text.split("\n")
    for index, part in enumerate(parts):
        if index > 0:
            ET.SubElement(run, W + "br")
        node = ET.SubElement(run, W + "t")
        node.text = part
        if part and (part[0].isspace() or part[-1].isspace()):
            node.set(XML_SPACE, "preserve")


def _render_paragraph(paragraph: ET.Element, context: Mapping[str, Any]) -> None:
    nodes = list(paragraph.iter(W + "t"))
    if not nodes:
        return

    joined = "".join(node.text or "" for node in nodes)
    if "{{" not in joined:
        return

    rendered = _render_inline(joined, context)
    parent_map = {child: parent for parent in paragraph.iter() for child in parent}
    run = parent_map.get(nodes[0])
    while run is not None and run.tag != W + "r":
        run = parent_map.get(run)
    for node in nodes[1:]:
        node.text = ""
        if XML_SPACE in node.attrib:
            del node.attrib[XML_SPACE]
    if "\n" in rendered:
        _set_paragraph_multiline(paragraph, nodes[0], run, rendered)
        return
    nodes[0].text = rendered
    if rendered and (rendered[0].isspace() or rendered[-1].isspace()):
        nodes[0].set(XML_SPACE, "preserve")
    elif XML_SPACE in nodes[0].attrib:
        del nodes[0].attrib[XML_SPACE]


_EXTRA_PARAGRAPHS: dict[int, list[ET.Element]] = {}


def _normalized_multiline_p_pr(paragraph: ET.Element) -> ET.Element:
    """pPr для многострочных значений: убираем отступы, сохраняем/задаём выравнивание."""
    p_pr = paragraph.find(W + "pPr")
    result = deepcopy(p_pr) if p_pr is not None else ET.Element(W + "pPr")
    ind = result.find(W + "ind")
    if ind is None:
        ind = ET.SubElement(result, W + "ind")
    for attr in ("left", "right", "firstLine", "hanging"):
        ind.set(W + attr, "0")
    jc = result.find(W + "jc")
    if jc is None:
        jc = ET.SubElement(result, W + "jc")
        jc.set(W + "val", "both")
    return result


def _set_paragraph_multiline(
    paragraph: ET.Element, first_text: ET.Element, run: ET.Element | None, text: str
) -> None:
    """Разворачивает переносы строк в отдельные абзацы (форматирование абзаца сохраняется)."""
    lines = text.split("\n")
    normalized_p_pr = _normalized_multiline_p_pr(paragraph)

    def apply_line(target_text_node: ET.Element, line: str) -> None:
        target_text_node.text = line
        if line and (line[0].isspace() or line[-1].isspace()):
            target_text_node.set(XML_SPACE, "preserve")
        elif XML_SPACE in target_text_node.attrib:
            del target_text_node.attrib[XML_SPACE]

    old_p_pr = paragraph.find(W + "pPr")
    if old_p_pr is not None:
        paragraph.remove(old_p_pr)
    paragraph.insert(0, normalized_p_pr)

    apply_line(first_text, lines[0])
    if len(lines) == 1:
        return

    extra: list[ET.Element] = []
    for line in lines[1:]:
        new_p = ET.Element(W + "p")
        new_p.append(deepcopy(normalized_p_pr))
        new_run = ET.SubElement(new_p, W + "r")
        if run is not None:
            r_pr = run.find(W + "rPr")
            if r_pr is not None:
                new_run.append(deepcopy(r_pr))
        t_node = ET.SubElement(new_run, W + "t")
        apply_line(t_node, line)
        extra.append(new_p)
    _EXTRA_PARAGRAPHS[id(paragraph)] = extra


def _marker_kind(paragraph: ET.Element) -> tuple[str, str] | None:
    text = _paragraph_text(paragraph)
    if match := _OPEN_MARKER_RE.match(text):
        return ("open", match.group(1))
    if match := _INVERTED_OPEN_MARKER_RE.match(text):
        return ("inverted", match.group(1))
    if match := _CLOSE_MARKER_RE.match(text):
        return ("close", match.group(1))
    return None


def _row_marker(row: ET.Element) -> tuple[str, str] | None:
    """Маркер цикла строк таблицы: вся строка состоит из одного плейсхолдера."""
    texts = [_paragraph_text(paragraph) for paragraph in row.iter(W + "p")]
    non_empty = [text for text in texts if text]
    if len(non_empty) != 1:
        return None
    text = non_empty[0]
    if match := _OPEN_MARKER_RE.match(text):
        return ("open", match.group(1))
    if match := _CLOSE_MARKER_RE.match(text):
        return ("close", match.group(1))
    return None


def _cell_properties(cell: ET.Element) -> ET.Element:
    tc_pr = cell.find(W + "tcPr")
    if tc_pr is None:
        tc_pr = ET.Element(W + "tcPr")
        cell.insert(0, tc_pr)
    return tc_pr


def _set_grid_span(cell: ET.Element, span: int) -> None:
    tc_pr = _cell_properties(cell)
    grid_span = tc_pr.find(W + "gridSpan")
    if grid_span is None:
        grid_span = ET.SubElement(tc_pr, W + "gridSpan")
    grid_span.set(W + "val", str(span))


def _set_vmerge(cell: ET.Element, kind: str) -> None:
    tc_pr = _cell_properties(cell)
    merge = tc_pr.find(W + "vMerge")
    if merge is None:
        merge = ET.SubElement(tc_pr, W + "vMerge")
    if kind == "restart":
        merge.set(W + "val", "restart")


def _bold_cell(cell: ET.Element) -> None:
    for paragraph in cell.iter(W + "p"):
        for run in paragraph.findall(W + "r"):
            r_pr = run.find(W + "rPr")
            if r_pr is None:
                r_pr = ET.Element(W + "rPr")
                run.insert(0, r_pr)
            if r_pr.find(W + "b") is None:
                ET.SubElement(r_pr, W + "b")
            if r_pr.find(W + "bCs") is None:
                ET.SubElement(r_pr, W + "bCs")


def _center_cell(cell: ET.Element) -> None:
    """Выравнивание по центру всех абзацев ячейки таблицы."""
    _set_cell_alignment(cell, "center")


def _justify_cell(cell: ET.Element) -> None:
    """Выравнивание по ширине всех абзацев ячейки таблицы."""
    _set_cell_alignment(cell, "both")


def _set_cell_alignment(cell: ET.Element, value: str) -> None:
    for paragraph in cell.iter(W + "p"):
        p_pr = paragraph.find(W + "pPr")
        if p_pr is None:
            p_pr = ET.Element(W + "pPr")
            paragraph.insert(0, p_pr)
        jc = p_pr.find(W + "jc")
        if jc is None:
            jc = ET.SubElement(p_pr, W + "jc")
        jc.set(W + "val", value)


def _apply_row_features(row: ET.Element, item: Any) -> None:
    """Объединение ячеек, жирный текст и центрирование по ключам элемента цикла.

    Поддерживаются необязательные ключи: `merge_columns` — первая ячейка
    растягивается на N столбцов; `vmerge` — `restart`/`continue` вертикально
    объединяет первую и последнюю ячейки; `bold_cells` — индексы ячеек
    (после объединения столбцов), которые выделяются жирным; `center_cells` —
    индексы ячеек, абзацы которых выравниваются по центру.
    """
    if not isinstance(item, Mapping):
        return
    cells = row.findall(W + "tc")
    if not cells:
        return
    merge_columns = item.get("merge_columns")
    if isinstance(merge_columns, int) and merge_columns > 1:
        span = min(merge_columns, len(cells))
        _set_grid_span(cells[0], span)
        for extra in cells[1:span]:
            row.remove(extra)
        cells = row.findall(W + "tc")
    vmerge = item.get("vmerge")
    if vmerge in ("restart", "continue") and len(cells) >= 2:
        _set_vmerge(cells[0], vmerge)
        _set_vmerge(cells[-1], vmerge)
    bold_cells = item.get("bold_cells")
    if isinstance(bold_cells, (list, tuple)):
        for index in bold_cells:
            if isinstance(index, int) and -len(cells) <= index < len(cells):
                _bold_cell(cells[index])
    center_cells = item.get("center_cells")
    if isinstance(center_cells, (list, tuple)):
        for index in center_cells:
            if isinstance(index, int) and -len(cells) <= index < len(cells):
                _center_cell(cells[index])
    justify_cells = item.get("justify_cells")
    if isinstance(justify_cells, (list, tuple)):
        for index in justify_cells:
            if isinstance(index, int) and -len(cells) <= index < len(cells):
                _justify_cell(cells[index])


def _render_table(table: ET.Element, context: Mapping[str, Any]) -> None:
    """Таблица с поддержкой циклов по строкам.

    Строка, целиком состоящая из `{{#name}}` или `{{/name}}`, задаёт границы
    повторяемого блока. Строки между маркерами копируются для каждого элемента.
    """
    rows = table.findall(W + "tr")
    index = 0
    while index < len(rows):
        row = rows[index]
        marker = _row_marker(row)
        if marker is None:
            _render_node(row, context)
            index += 1
            continue

        kind, name = marker
        if kind == "close":
            index += 1
            continue

        close_index = None
        for candidate_index in range(index + 1, len(rows)):
            if _row_marker(rows[candidate_index]) == ("close", name):
                close_index = candidate_index
                break
        if close_index is None:
            index += 1
            continue

        items = _resolve(context, name)
        if not isinstance(items, (list, tuple)):
            items = []
        block_rows = rows[index + 1 : close_index]
        copies: list[ET.Element] = []
        for item_index, item in enumerate(items):
            item_context = _item_context(context, item, item_index == len(items) - 1)
            for source_row in block_rows:
                copy = deepcopy(source_row)
                _render_node(copy, item_context)
                _apply_row_features(copy, item)
                copies.append(copy)

        # Индекс первой строки блока нужно считать среди ВСЕХ детей w:tbl:
        # перед w:tr идут w:tblPr и w:tblGrid, поэтому индекс строки из findall
        # не совпадает с индексом ребёнка. Вставка по индексу строки смещала
        # скопированные строки выше шапки таблицы.
        first_child_index = list(table).index(rows[index])
        for element in rows[index : close_index + 1]:
            table.remove(element)
        for offset, copy in enumerate(copies):
            table.insert(first_child_index + offset, copy)

        rows = table.findall(W + "tr")
        index += len(copies)


def _render_node(node: ET.Element, context: Mapping[str, Any]) -> None:
    if node.tag == W + "tbl":
        _render_table(node, context)
        return
    if node.tag == W + "p":
        _render_paragraph(node, context)
        return

    children = list(node)
    index = 0
    while index < len(children):
        child = children[index]
        marker = _marker_kind(child) if child.tag == W + "p" else None
        if marker is None:
            _render_node(child, context)
            extras = _EXTRA_PARAGRAPHS.pop(id(child), None) if child.tag == W + "p" else None
            if extras:
                for offset, extra in enumerate(extras):
                    node.insert(index + 1 + offset, extra)
                children = list(node)
                index += 1 + len(extras)
                continue
            index += 1
            continue

        kind, name = marker
        if kind == "close":
            index += 1
            continue

        close_index = None
        # Вложенные блоки с тем же именем: считаем глубину, чтобы найти
        # парный закрывающий маркер (например, `{{^name}}` с `{{#name}}` внутри).
        depth = 0
        for candidate_index in range(index + 1, len(children)):
            candidate = children[candidate_index]
            candidate_marker = _marker_kind(candidate) if candidate.tag == W + "p" else None
            if candidate_marker is None:
                continue
            candidate_kind, candidate_name = candidate_marker
            if candidate_name != name:
                continue
            if candidate_kind == "close":
                if depth == 0:
                    close_index = candidate_index
                    break
                depth -= 1
            else:
                depth += 1
        if close_index is None:
            index += 1
            continue

        if kind == "inverted":
            # Блочная inverted-секция `{{^name}} … {{/name}}`: при истинном
            # значении блок убирается целиком, при пустом — остаются только
            # маркеры, содержимое рендерится как обычно (вложенные циклы
            # обрабатываются следующими итерациями этого же цикла).
            if bool(_resolve(context, name)):
                for element in children[index : close_index + 1]:
                    node.remove(element)
            else:
                node.remove(children[index])
                node.remove(children[close_index])
            children = list(node)
            continue

        items = _resolve(context, name)
        if not isinstance(items, (list, tuple)):
            # Блочная секция по скалярному значению (семантика Mustache):
            # истинное значение — маркеры убираются и блок рендерится один раз,
            # ложное — блок убирается целиком.
            if bool(items):
                node.remove(children[index])
                node.remove(children[close_index])
            else:
                for element in children[index : close_index + 1]:
                    node.remove(element)
            children = list(node)
            continue
        block = children[index + 1 : close_index]
        copies: list[ET.Element] = []
        for item_index, item in enumerate(items):
            item_context = _item_context(context, item, item_index == len(items) - 1)
            for element in block:
                copy = deepcopy(element)
                _render_node(copy, item_context)
                copies.append(copy)

        for element in children[index : close_index + 1]:
            node.remove(element)
        for offset, copy in enumerate(copies):
            node.insert(index + offset, copy)

        children = list(node)
        index += len(copies)


def _serialize(root: ET.Element) -> bytes:
    xml: str = ET.tostring(root, encoding="utf-8", xml_declaration=True).decode("utf-8")
    match = re.search(r"<(?![?!])[A-Za-z_][\w.:-]*", xml)
    if match is not None:
        end = xml.index(">", match.start())
        start_tag = xml[match.start() : end]
        missing = [
            f'xmlns:{prefix}="{uri}"'
            for prefix, uri in _EXTRA_NAMESPACES.items()
            if f"xmlns:{prefix}=" not in start_tag
        ]
        if missing:
            xml = xml[:end] + " " + " ".join(missing) + xml[end:]
    return xml.encode("utf-8")


def _style_attestation_rows(root: ET.Element) -> None:
    """Промежуточная аттестация: жирный только текст названия (часы не трогаем)."""
    for row in root.iter(W + "tr"):
        cells = row.findall(W + "tc")
        if not cells:
            continue
        first_text = " ".join(_paragraph_text(p) for p in cells[0].iter(W + "p")).strip().lower()
        if "промежуточная аттестация" not in first_text:
            continue
        for paragraph in cells[0].iter(W + "p"):
            for run in paragraph.findall(W + "r"):
                r_pr = run.find(W + "rPr")
                if r_pr is None:
                    r_pr = ET.Element(W + "rPr")
                    run.insert(0, r_pr)
                if r_pr.find(W + "b") is None:
                    ET.SubElement(r_pr, W + "b")
                if r_pr.find(W + "bCs") is None:
                    ET.SubElement(r_pr, W + "bCs")


class DocxTemplateRenderer:
    """Рендерит DOCX-шаблон, сохраняя структуру документа."""

    def __init__(self, template: bytes) -> None:
        self._template = template

    def render(self, context: Mapping[str, Any], template_bytes: bytes | None = None) -> bytes:
        source_bytes = template_bytes if template_bytes is not None else self._template
        with ZipFile(BytesIO(source_bytes)) as source:
            parts = {name: source.read(name) for name in source.namelist()}

        for name, raw in list(parts.items()):
            if not (name.startswith("word/") and name.endswith(".xml")):
                continue
            root = ET.fromstring(raw)
            _render_node(root, context)
            _style_attestation_rows(root)
            parts[name] = _serialize(root)

        output = BytesIO()
        with ZipFile(output, "w", ZIP_DEFLATED) as target:
            for name, raw in parts.items():
                target.writestr(name, raw)
        return output.getvalue()
