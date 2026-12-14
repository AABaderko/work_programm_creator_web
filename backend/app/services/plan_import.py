"""Разбор XML-файлов учебных планов (.osf/.onf) в промежуточные схемы."""

from __future__ import annotations

import re
from datetime import datetime
from xml.etree import ElementTree as ET

from app.core.auditorium_text import normalize_auditorium_name
from app.core.competency_text import normalize_competency_name
from app.core.exceptions import ValidationError
from app.core.plan_constants import (
    BASE_SECTIONS,
    CONTROL_TYPES,
    DOCUMENT_TYPE_SPO,
    PROGRAM_KIND_PROFESSION,
    PROGRAM_KIND_SPECIALTY,
    SKIP_SECTION_CODES,
    SUPPORTED_DOCUMENT_TYPES,
    SUPPORTED_FGOS_VERSION,
    is_professional_training_section,
)
from app.schemas.plan_import import (
    AuditoriumImport,
    CompetencyImport,
    DisciplineImport,
    PlanImportData,
    PracticeImport,
    SectionImport,
)

_DISCIPLINE_HOURS = {
    "o_maxN": "total_hours",
    "o_samN": "self_study_hours",
    "o_newCons": "consultation_hours",
    "o_newsCons": "consultation_hours",
    "itogo_oN": "mandatory_hours",
    "itogo_teory": "theory_hours",
    "itogo_pract": "practice_hours",
    "itogo_lab": "lab_hours",
    "itogo_sem": "seminar_hours",
    "itogo_iz": "individual_hours",
    "itogo_grz": "group_hours",
    "itgog_grz": "group_hours",
    "itogo_kp": "course_project_hours",
    "itogo_att": "attestation_hours",
    "itogo_ip": "project_hours",
}

_SEMESTER_HOURS = {
    "samN": "self_study_hours",
    "newCons": "consultation_hours",
    "itogo": "total_hours",
    "lect": "lecture_hours",
    "pr": "practice_hours",
    "lab": "lab_hours",
    "hsem": "seminar_hours",
    "IZ": "individual_hours",
    "GrZ": "group_hours",
    "KP": "course_project_hours",
    "att": "attestation_hours",
    "IP": "project_hours",
    "hours": "total_hours",
}

_DATE_FORMATS = ("%d.%m.%Y %H:%M:%S", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d")


def _text(element: ET.Element, name: str) -> str:
    return (element.get(name) or "").strip()


# Кого одобрили план: слова приписки «План одобрен на заседании …» в WhoRatif
# не сохраняются — приписка добавляется только на фронтенде.
_RATIF_STOP_WORDS = frozenset({"план", "одобрен", "на", "заседании"})


def _clean_ratif_name(raw: str) -> str | None:
    """Убирает из WhoRatif слова приписки: «План одобрен на заседании Педагогического
    Совета» → «Педагогического Совета»."""
    tokens = [token for token in re.split(r"[\s,;.]+", raw) if token]
    kept = [token for token in tokens if token.lower() not in _RATIF_STOP_WORDS]
    cleaned = " ".join(kept).strip()
    return cleaned or None


def _parse_datetime(value: str, field: str) -> datetime | None:
    if not value:
        return None
    for date_format in _DATE_FORMATS:
        try:
            return datetime.strptime(value, date_format)
        except ValueError:
            continue
    raise ValidationError(f"Неверный формат даты в поле {field}: {value}")


def _parse_int(value: str, field: str) -> int | None:
    if not value:
        return None
    try:
        return int(value)
    except ValueError as exc:
        raise ValidationError(f"Неверное числовое значение в поле {field}: {value}") from exc


def _hours(element: ET.Element, mapping: dict[str, str]) -> dict[str, int | None]:
    result: dict[str, int | None] = {}
    for source, target in mapping.items():
        value = _text(element, source)
        if value:
            result[target] = _parse_int(value, source)
    return result


def _version(root: ET.Element) -> str:
    ost = _text(root, "OST").replace(",", ".")
    fgos4 = _text(root, "FGOS4").lower() == "true"
    fgos_plus = _text(root, "FGOSPlus").lower() == "true"
    version = ost or ("4" if fgos4 else "3.5" if fgos_plus else "3")
    if version not in {"4", "4.0"}:
        raise ValidationError(
            f"ФГОС версии {version} не поддерживается. Поддерживается только версия 4"
        )
    return SUPPORTED_FGOS_VERSION


def _document_kind(root: ET.Element) -> tuple[str, str]:
    """Вернуть уровень образования и вид программы по типу документа из файла."""
    parts = _text(root, "type").split()
    source_type = parts[-1].lower() if parts else ""
    if source_type not in SUPPORTED_DOCUMENT_TYPES:
        raise ValidationError("Не указан или не поддерживается тип документа (РУП СПО / РУП НПО)")
    # Уровень образования всегда СПО, а тип РУП из файла задаёт вид программы:
    # РУП СПО — специальность, РУП НПО — профессия.
    program_kind = PROGRAM_KIND_PROFESSION if source_type == "нпо" else PROGRAM_KIND_SPECIALTY
    return DOCUMENT_TYPE_SPO, program_kind


def _education_form(value: str) -> str:
    form = value.lower().rstrip(".,")
    if form.startswith("очн"):
        return "очная"
    if form.startswith("заочн"):
        return "заочная"
    raise ValidationError(f"Неподдерживаемая форма обучения: {value}")


def _group_name(file_name: str) -> str | None:
    match = re.search(r"группа\s*([^_\\/]+?)(?:_|\.|$)", file_name, flags=re.IGNORECASE)
    if match is None:
        return None
    group = match.group(1).strip()
    return group or None


def _parse_sections(plan: ET.Element) -> list[SectionImport]:
    base_codes = {section[0]: section[3] for section in BASE_SECTIONS}
    last_base_code: int | None = None
    sections: list[SectionImport] = []
    for block in plan.findall("block"):
        code = _parse_int(_text(block, "code"), "block/@code")
        if code is None:
            raise ValidationError("Не указан код раздела (block/@code)")
        if code in SKIP_SECTION_CODES:
            continue
        name = _text(block, "name")
        code_name = _text(block, "index")
        if code in base_codes:
            last_base_code = code
            group_code = base_codes[code]
        else:
            group_code = last_base_code
        sections.append(
            SectionImport.model_validate(
                {
                    "number": code,
                    "name": name or code_name or f"Раздел {code}",
                    "code": code_name,
                    "group_code": group_code,
                }
            )
        )
    return sections


def _parse_competencies(root: ET.Element) -> tuple[list[CompetencyImport], set[int]]:
    container = root.find("Competences")
    if container is None:
        raise ValidationError("Не найден элемент Competences с компетенциями")
    competencies: list[CompetencyImport] = []
    codes: set[int] = set()
    for item in container.findall("item"):
        code = _parse_int(_text(item, "code"), "item/@code")
        # Индекс в файле может заканчиваться точкой, в приложении она не нужна.
        index = _text(item, "index").rstrip(".")
        name = normalize_competency_name(_text(item, "name"))
        if code is None or not name:
            raise ValidationError("У компетенции не указаны code (число) или name")
        competencies.append(
            CompetencyImport.model_validate({"code": code, "index": index, "name": name})
        )
        codes.add(code)
    return competencies, codes


def _competency_codes(element: ET.Element, known: set[int], context: str) -> list[int]:
    raw = _text(element, "Cmptns")
    codes = list(dict.fromkeys(code.strip() for code in raw.split("&") if code.strip()))
    parsed: list[int] = []
    for code in codes:
        number = _parse_int(code, "Cmptns")
        if number is None:
            raise ValidationError(f"{context}: неверный номер компетенции: {code}")
        parsed.append(number)
    unknown = [code for code in parsed if code not in known]
    if unknown:
        raise ValidationError(
            f"{context}: ссылка на неизвестные номера компетенций: "
            + ", ".join(str(code) for code in unknown)
        )
    return parsed


def _parse_discipline_semesters(disc: ET.Element) -> list[dict[str, object]]:
    semesters: list[dict[str, object]] = []
    for semester in disc.findall("./semesters_info/semester"):
        number = _parse_int(_text(semester, "num"), "semester/@num")
        if number is None:
            raise ValidationError("У семестра дисциплины не указан номер")
        controls: list[int] = []
        for control in semester.findall("control"):
            control_id = _parse_int(_text(control, "ID"), "control/@ID")
            if control_id is None:
                raise ValidationError("У аттестации не указан тип (ID)")
            if control_id not in CONTROL_TYPES:
                raise ValidationError(
                    f"Неподдерживаемый тип промежуточной аттестации: {control_id}"
                )
            controls.append(control_id)
        data: dict[str, object] = {"number": number, "controls": controls}
        data.update(_hours(semester, _SEMESTER_HOURS))
        semesters.append(data)
    return semesters


def _parse_disciplines(plan: ET.Element, known: set[int]) -> list[DisciplineImport]:
    disciplines: list[DisciplineImport] = []
    base_codes = {section[0]: section[3] for section in BASE_SECTIONS}
    last_base_code: int | None = None
    for block in plan.findall("block"):
        section_number = _parse_int(_text(block, "code"), "block/@code")
        if section_number in SKIP_SECTION_CODES:
            continue
        if section_number is None:
            raise ValidationError("Не указан код раздела (block/@code)")
        if section_number in base_codes:
            last_base_code = section_number
        # Подразделы без кода базового раздела относятся к последнему базовому,
        # как и в _parse_sections; у базовых разделов берём сам номер блока,
        # чтобы дисциплины блока «ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА» узнались по нему.
        section_group = section_number if section_number in base_codes else last_base_code
        for disc in block.findall("disc"):
            name = _text(disc, "name")
            if not name:
                raise ValidationError("У дисциплины не указано название")
            data: dict[str, object] = {
                "index": _text(disc, "index") or None,
                "name": name,
                "section_number": section_number,
                "competency_codes": _competency_codes(disc, known, f"Дисциплина «{name}»"),
                "semesters": _parse_discipline_semesters(disc),
            }
            data.update(_hours(disc, _DISCIPLINE_HOURS))
            data["variative_hours"] = _variative_hours(disc, name, section_number, section_group)
            disciplines.append(DisciplineImport.model_validate(data))
    return disciplines


def _variative_hours(
    disc: ET.Element, name: str, section_number: int, section_group: int | None
) -> int | None:
    """Часы вариативной части (max_Var) дисциплины.

    Вариативная часть есть только у дисциплин раздела «ПРОФЕССИОНАЛЬНАЯ
    ПОДГОТОВКА» и его подразделов; в остальных разделах атрибут max_Var
    задавать нельзя.
    """
    max_var = _parse_int(_text(disc, "max_Var"), "disc/@max_Var")
    if max_var is None:
        return None
    if not is_professional_training_section(section_number, section_group):
        raise ValidationError(
            f"Дисциплина «{name}»: вариативная часть (max_Var) задается только "
            "для дисциплин раздела «ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА» и его подразделов"
        )
    return max_var


def _parse_practices(plan: ET.Element, known: set[int]) -> list[PracticeImport]:
    practices: list[PracticeImport] = []
    for block in plan.findall("block"):
        section_number = _parse_int(_text(block, "code"), "block/@code")
        if section_number in SKIP_SECTION_CODES:
            continue
        for practice in block.findall("practice"):
            name = _text(practice, "name")
            if not name:
                raise ValidationError("У практики не указано название")
            semesters: list[dict[str, object]] = []
            for semester in practice.findall("./semesters_info/semester"):
                raw_hours = _text(semester, "hours")
                if not raw_hours:
                    continue
                ex_type = _text(semester, "ex_type")
                if ex_type and ex_type.lower().rstrip(".,") not in {"на чел", "на человек"}:
                    raise ValidationError(
                        f"Практика «{name}»: неподдерживаемый тип распределения часов: {ex_type}"
                    )
                number = _parse_int(_text(semester, "num"), "semester/@num")
                if number is None:
                    raise ValidationError("У семестра практики не указан номер")
                semesters.append(
                    {
                        "number": number,
                        "hours": _parse_int(raw_hours, "semester/@hours"),
                        "weeks": _parse_int(_text(semester, "weeks"), "semester/@weeks"),
                        "cwe": _parse_int(_text(semester, "CWE"), "semester/@CWE"),
                    }
                )
            data: dict[str, object] = {
                "index": _text(practice, "index") or None,
                "name": name,
                "section_number": section_number,
                "total_hours": _parse_int(_text(practice, "o_maxN"), "practice/@o_maxN"),
                "competency_codes": _competency_codes(practice, known, f"Практика «{name}»"),
                "semesters": semesters,
            }
            practices.append(PracticeImport.model_validate(data))
    return practices


def _parse_auditoriums(root: ET.Element) -> list[AuditoriumImport]:
    """Разобрать Auditoriums/Row: строки с двоеточием — группы аудиторий."""
    container = root.find("Auditoriums")
    if container is None:
        return []
    rows: list[AuditoriumImport] = []
    for row in container.findall("Row"):
        raw_name = _text(row, "name")
        if not raw_name:
            continue
        name, is_group = normalize_auditorium_name(raw_name)
        if not name:
            continue
        rows.append(
            AuditoriumImport.model_validate(
                {
                    "num_order": _parse_int(_text(row, "num_order"), "Row/@num_order"),
                    "name": name,
                    "is_group": is_group,
                }
            )
        )
    return rows


def parse_plan(file_name: str, content: bytes) -> PlanImportData:
    """Разобрать файл учебного плана. Ошибки — доменный ValidationError (422)."""
    if not content:
        raise ValidationError("Файл учебного плана пуст")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise ValidationError(f"Файл не является корректным XML: {exc}") from exc
    if root.tag != "Document":
        raise ValidationError(f"Ожидался корневой элемент Document, получен {root.tag}")

    version = _version(root)
    document_type, program_kind = _document_kind(root)
    title = root.find("Title")
    if title is None:
        raise ValidationError("Не найден элемент Title с описанием специальности")
    plan = root.find("Plan")
    if plan is None:
        raise ValidationError("Не найден элемент Plan с учебным планом")

    missing: list[str] = []
    spec_code = _text(title, "spec_shifr")
    spec_name = _text(title, "spec_name")
    year_begin_raw = _text(title, "year_begin")
    ed_form_raw = _text(title, "ed_form")
    gos_date_raw = _text(title, "GOS_date")
    ryp_number = _text(title, "RYP_number")
    if not spec_code:
        missing.append("шифр специальности (Title/@spec_shifr)")
    if not spec_name:
        missing.append("наименование специальности (Title/@spec_name)")
    if not year_begin_raw:
        missing.append("год начала подготовки (Title/@year_begin)")
    if not ed_form_raw:
        missing.append("форма обучения (Title/@ed_form)")
    if not gos_date_raw:
        missing.append("дата утверждения ФГОС (Title/@GOS_date)")
    if not ryp_number:
        missing.append("номер протокола ФГОС (Title/@RYP_number)")
    year_begin = _parse_int(year_begin_raw, "Title/@year_begin")
    if year_begin is None:
        missing.append("корректный год начала подготовки (Title/@year_begin)")
    if missing:
        raise ValidationError("В файле отсутствуют обязательные поля: " + "; ".join(missing))

    ratif = title.find("Ratif")
    ratif_number = _text(ratif, "RatifDocNum") if ratif is not None else ""
    ratif_date_raw = _text(ratif, "RatifDate") if ratif is not None else ""
    ratif_name = _clean_ratif_name(_text(ratif, "WhoRatif")) if ratif is not None else None

    competencies, known_codes = _parse_competencies(root)
    data: dict[str, object] = {
        "file_name": file_name,
        "group_name": _group_name(file_name),
        "spec_code": spec_code,
        "spec_name": spec_name,
        "fgos_version": version,
        "document_type": document_type,
        "program_kind": program_kind,
        "ed_form": _education_form(ed_form_raw),
        "year_begin": year_begin,
        "fgos_number": ryp_number,
        "fgos_date": _parse_datetime(gos_date_raw, "GOS_date"),
        "ratif_number": ratif_number or None,
        "ratif_date": _parse_datetime(ratif_date_raw, "RatifDate"),
        "ratif_name": ratif_name,
        "sections": _parse_sections(plan),
        "competencies": competencies,
        "disciplines": _parse_disciplines(plan, known_codes),
        "practices": _parse_practices(plan, known_codes),
        "auditoriums": _parse_auditoriums(root),
    }
    return PlanImportData.model_validate(data)
