"""Черновик, пошаговое сохранение и генерация рабочих программ."""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from datetime import datetime
from typing import Any, Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.assessment_text import split_assessment_items
from app.core.bibliography import build_reference, sort_publications
from app.core.competency_text import normalize_competency_name
from app.core.docx_renderer import DocxTemplateRenderer
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.plan_constants import (
    ATTESTATION_CONTROL_TYPES,
    CONTROL_TYPES,
    COURSE_PROJECT_CONTROL_TYPES,
    DIFF_CREDIT_CONTROL_TYPE,
    DIFF_CREDIT_LECTURE_HOURS,
    PROGRAM_KIND_PROFESSION,
    PROGRAM_KIND_SPECIALTY,
)
from app.core.practical_components import (
    DEFAULT_PRACTICAL_COMPONENTS,
    HOUR_COMPONENT_CODES,
    HOUR_COMPONENT_LABELS,
)
from app.core.work_program_text import has_letter_edges
from app.models.auditorium import Auditorium
from app.models.discipline import Discipline, DisciplineControl, DisciplineSemester
from app.models.educational_plan import EducationalPlan
from app.models.publication import Publication
from app.models.sample_program_content import SampleProgramContent
from app.models.stored_file import StoredFile
from app.models.user import User
from app.models.work_program import (
    ASSESSMENT_SECTION_KNOWLEDGE,
    ASSESSMENT_SECTION_SKILLS,
    EDITION_CATEGORY_ADDITIONAL,
    EDITION_CATEGORY_MAIN,
    THEME_ENTRY_CONTENT,
    THEME_ENTRY_INDIVIDUAL_PROJECT,
    THEME_ENTRY_LAB,
    THEME_ENTRY_LECTURE,
    THEME_ENTRY_PRACTICE,
    THEME_ENTRY_SELF_STUDY,
    SampleProgram,
    WorkProgram,
    WorkProgramAssessmentRow,
    WorkProgramCompetencyRow,
    WorkProgramEdition,
    WorkProgramSection,
    WorkProgramTheme,
    WorkProgramThemeEntry,
)
from app.repositories.auditorium import AuditoriumGroupRepository, AuditoriumRepository
from app.repositories.college_profile import CollegeProfileRepository
from app.repositories.competency import CompetencyRepository
from app.repositories.department import DepartmentRepository
from app.repositories.educational_plan import EducationalPlanRepository
from app.repositories.plan_base import PlanEntityRepository
from app.repositories.position import PositionRepository
from app.repositories.publication import PublicationRepository
from app.repositories.sample_program import SampleProgramRepository
from app.repositories.specialty_department import SpecialtyDepartmentRepository
from app.repositories.user import UserRepository
from app.repositories.work_program import WorkProgramRepository
from app.repositories.work_program_settings import WorkProgramSettingsRepository
from app.schemas.work_program import (
    MAX_STEP,
    SAMPLE_STATUS_READY,
    AssessmentRowRead,
    AssessmentRowWrite,
    AvailableDisciplineRead,
    CompetencyRowRead,
    EditionRead,
    HoursRead,
    HoursRowRead,
    HoursUpdate,
    ResponsiblePersonRead,
    ResponsiblePersonWrite,
    SampleContentData,
    SampleContentFullRead,
    SampleContentRead,
    SampleProgramRead,
    SectionRead,
    SectionWrite,
    SemesterHoursRead,
    ThemeEntryRead,
    ThemeRead,
    ThemeWrite,
    ValidationItemRead,
    WorkProgramCompetencyRead,
    WorkProgramCreate,
    WorkProgramDetail,
    WorkProgramRead,
    WorkProgramUpdate,
)
from app.services.pdf_converter import PdfConverter
from app.services.stored_file import StoredFileService

DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_CONTENT_TYPE = "application/pdf"
_POSITION_CODES = ("deputy_ur", "head_umr")
_PRIVILEGED_ROLE_CODES = frozenset({"admin", "manager"})
_MAX_SAMPLE_SIZE = 30 * 1024 * 1024

# Подписи ответственных лиц. Текст хранится в программе, а не вычисляется
# заново при каждом открытии; связанное значение показывается отдельно.
RESPONSIBLE_CREATOR = "Составитель"
RESPONSIBLE_CMK_CHAIR = "Председатель ЦМК"
RESPONSIBLE_PROTOCOL = "Протокол"
RESPONSIBLE_FGOS_ORDER = "Приказ ФГОС"
RESPONSIBLE_DEPARTMENT_HEAD = "Заведующий отделением"
RESPONSIBLE_DEPUTY_UR = "Заместитель директора по УР"
RESPONSIBLE_HEAD_UMR = "Заведующий отделом по УМР"

_POSITION_RESPONSIBLE_LABELS = {
    "deputy_ur": RESPONSIBLE_DEPUTY_UR,
    "head_umr": RESPONSIBLE_HEAD_UMR,
}

_DISCIPLINE_HOUR_FIELDS: dict[str, str] = {
    "theory": "theory_hours",
    "practice": "practice_hours",
    "lab": "lab_hours",
    "course_project": "course_project_hours",
    "consultations": "consultation_hours",
    "self_study": "self_study_hours",
    "mandatory": "mandatory_hours",
    "attestation": "attestation_hours",
}

_EDUCATION_LEVEL_TERMS: dict[str, dict[str, object]] = {
    "спо": {
        "is_spo": True,
        "is_npo": False,
        "education_level": "СПО",
        "education_level_nominative": "среднее профессиональное",
        "education_level_genitive": "среднего профессионального",
    },
    "нпо": {
        "is_spo": False,
        "is_npo": True,
        "education_level": "НПО",
        "education_level_nominative": "начальное профессиональное",
        "education_level_genitive": "начального профессионального",
    },
}

_PROGRAM_KIND_TERMS: dict[str, dict[str, object]] = {
    PROGRAM_KIND_PROFESSION: {
        "is_profession": True,
        "is_specialty": False,
        "program_type_nominative": "профессия",
        "program_type_genitive": "профессии",
    },
    PROGRAM_KIND_SPECIALTY: {
        "is_profession": False,
        "is_specialty": True,
        "program_type_nominative": "специальность",
        "program_type_genitive": "специальности",
    },
}


def _plan_kind_context(document_type: str, program_kind: str) -> dict[str, object]:
    """Производные поля плана: уровень СПО/НПО, вид программы и падежи слов."""
    level_terms = _EDUCATION_LEVEL_TERMS.get(document_type.lower(), _EDUCATION_LEVEL_TERMS["спо"])
    kind_terms = _PROGRAM_KIND_TERMS.get(program_kind, _PROGRAM_KIND_TERMS[PROGRAM_KIND_SPECIALTY])
    return {
        **level_terms,
        **kind_terms,
        "profession_nominative": "профессия",
        "profession_genitive": "профессии",
        "specialty_nominative": "специальность",
        "specialty_genitive": "специальности",
    }


def _is_variative_discipline(discipline: Discipline) -> bool:
    """Вариативная дисциплина: вариативная часть равна всем часам (o_maxN)."""
    return (
        discipline.variative_hours is not None
        and discipline.total_hours is not None
        and discipline.variative_hours == discipline.total_hours
    )


def _discipline_part_context(discipline: Discipline) -> dict[str, object]:
    """Тип части дисциплины для шаблона в двух падежах (всегда со строчной буквы)."""
    variative = _is_variative_discipline(discipline)
    return {
        # Именительный: «... — вариативная часть».
        "part": "вариативная" if variative else "обязательная",
        # Творительный: «... является вариативной частью».
        "part_instrumental": "вариативной" if variative else "обязательной",
        "is_variative": variative,
    }


def _file_base_name(group_name: str | None, discipline_name: str) -> str:
    """Имя файла «РП <группа> <дисциплина>» без запрещённых в именах файлов символов."""
    parts = ["РП", group_name or "", discipline_name]
    base = " ".join(part for part in parts if part.strip())
    base = re.sub(r"[\\/:*?\"<>|\r\n\t]+", " ", base)
    return re.sub(r"\s+", " ", base).strip()[:180] or "РП"


def _strip_plan_prefix(title: str, *, kind: str) -> str:
    """Убрать автонумерацию из названия («Раздел 1. Введение» → «Введение»).

    Номерные префиксы «Раздел 1.» и «Тема 1.2.» дублируются при переносе
    и в рабочей программе не нужны: нумерация считается автоматически.
    """
    result = title.strip()
    pattern = re.compile(rf"^{kind}\s*\d+(?:\.\d+)*\s*[.:)\\-]*\s*", re.IGNORECASE)
    # Префикс может задваиваться («Раздел 1. Раздел 1. ...»), срезаем циклом.
    for _ in range(3):
        stripped = pattern.sub("", result, count=1)
        if stripped == result:
            break
        result = stripped.strip()
    return result or title.strip()


def _theme_weight(theme: ThemeWrite) -> int:
    return int(theme.total_hours or 0) + sum(int(entry.hours or 0) for entry in theme.entries)


# Висячие знаки по краям формулировок умений и знаний (скобки разрешены).
_COMPETENCY_EDGE_CHARS = " \t:;,.-–—-*•·\"'«»"


def _normalized_code(value: str | None) -> str:
    """Код для сверки: буквы и цифры без разделителей и ведущих нулей.

    Убирает ВСЕ пробелы, точки, дефисы и прочие знаки и ведущие нули в
    числах, чтобы «ОК. 01», «ОК 1», «ок1» и «ОК-01» считались одним кодом.
    Используется только для сопоставления, не для отображения.
    """
    text = (value or "").upper()
    segments = [segment for segment in re.split(r"[^\wА-Яа-яЁё]+", text) if segment]
    normalized: list[str] = []
    for segment in segments:
        normalized.append(re.sub(r"\d+", lambda match: str(int(match.group())), segment))
    return "".join(normalized)


def _normalized_name(value: str | None) -> str:
    """Название дисциплины: нижний регистр, без пунктуации и пробелов."""
    return re.sub(r"[^0-9а-яёa-z]+", "", (value or "").lower())


def _content_matches(
    content: SampleProgramContent,
    *,
    discipline_code: str | None,
    discipline_name: str,
    spec_code: str | None,
) -> bool:
    """Подходит ли извлечённая программа к дисциплине и специальности РП."""
    code_match = bool(
        content.discipline_code
        and discipline_code
        and _normalized_code(content.discipline_code) == _normalized_code(discipline_code)
    )
    name_match = _normalized_name(content.discipline_name) == _normalized_name(discipline_name)
    if not (code_match or name_match):
        return False
    # Специальность сверяем, только если она известна у обеих записей.
    spec_mismatch = (
        content.spec_code
        and spec_code
        and _normalized_code(content.spec_code) != _normalized_code(spec_code)
    )
    return not spec_mismatch


def _attestation_type_label(control_type: int) -> str | None:
    """Название типа аттестации для строки «Промежуточная аттестация (…)»."""
    if control_type in COURSE_PROJECT_CONTROL_TYPES:
        return None
    return CONTROL_TYPES.get(control_type)


# Поля семестра, из которых берутся часы для дифференцированного зачета:
# сначала лекционные, при их отсутствии — практические, затем лабораторные.
_DIFF_CREDIT_SOURCE_FIELDS: tuple[str, ...] = ("lecture_hours", "practice_hours", "lab_hours")
# Названия источников для подсказки «Часы перенесены из …».
_DIFF_CREDIT_SOURCE_LABELS: dict[str, str] = {
    "lecture_hours": "лекций",
    "practice_hours": "практических занятий",
    "lab_hours": "лабораторных работ",
}


def _diff_credit_moves_by_semester(
    discipline: Discipline,
    controls: list[DisciplineControl],
    mandatory_diff_credits: bool,
) -> dict[uuid.UUID, dict[str, int]]:
    """Часы, перенесенные в диф. зачет, по семестрам и полям-источникам.

    Работает только если часы промежуточной аттестации в плане не указаны:
    в семестре с диф. зачетом сначала берутся часы из лекций, при их отсутствии
    — из практических, затем лабораторных. Возвращает {semester_id: {field: hours}}.
    """
    if not mandatory_diff_credits:
        return {}
    semester_by_id = {semester.id: semester for semester in discipline.semesters}
    diff_semesters: dict[uuid.UUID, DisciplineSemester] = {}
    for control in controls:
        if control.control_type != DIFF_CREDIT_CONTROL_TYPE:
            continue
        semester = semester_by_id.get(control.semester_id)
        if semester is None or int(semester.attestation_hours or 0) > 0:
            continue
        diff_semesters.setdefault(semester.id, semester)
    result: dict[uuid.UUID, dict[str, int]] = {}
    for semester in sorted(diff_semesters.values(), key=lambda item: item.number):
        for field in _DIFF_CREDIT_SOURCE_FIELDS:
            available = int(getattr(semester, field) or 0)
            if available > 0:
                result[semester.id] = {field: min(DIFF_CREDIT_LECTURE_HOURS, available)}
                break
    return result


def _diff_credit_sources(
    discipline: Discipline,
    controls: list[DisciplineControl],
    mandatory_diff_credits: bool,
) -> dict[str, int]:
    """Часы, перешедшие в дифференцированный зачет, по полю-источнику семестра."""
    moved_by_field: dict[str, int] = defaultdict(int)
    moves = _diff_credit_moves_by_semester(discipline, controls, mandatory_diff_credits)
    for moved in moves.values():
        for field, hours in moved.items():
            moved_by_field[field] += hours
    return dict(moved_by_field)


def _attestation_split(
    discipline: Discipline,
    controls: list[DisciplineControl],
    mandatory_diff_credits: bool,
    attestation_total: int,
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Промежуточная аттестация, разбитая по типам из учебного плана.

    Общее количество часов аттестации распределяется по типам из промежуточной
    аттестации плана («Экзамен», «Зачет», «Дифференцированный зачет», …) и
    возвращается строками вида «Промежуточная аттестация (Экзамен)». Типы
    курсового проектирования (проект, работа) к часам аттестации не относятся.

    Если переключатель «Обязательные дифференцированные зачеты» включен и часы
    аттестации в учебном плане не указаны, то в семестре с дифференцированным
    зачетом последняя лекция идет в счет диф зачета (при отсутствии лекционных
    часов — практические или лабораторные): ее часы переходят в аттестацию.
    Строки аттестации, созданные из перенесенных часов, получают `moved_from` —
    названия источников («лекций», «практических занятий», …). Возвращает
    строки аттестации и часы по полям-источникам, перешедшие в диф зачет.
    """
    semester_by_id = {semester.id: semester for semester in discipline.semesters}
    types_by_semester: dict[int, set[int]] = defaultdict(set)
    for control in controls:
        semester = semester_by_id.get(control.semester_id)
        if semester is None:
            continue
        if _attestation_type_label(control.control_type) is None:
            continue
        types_by_semester[semester.number].add(control.control_type)

    hours_by_type: dict[int, int] = defaultdict(int)
    found_types: set[int] = set()
    for types in types_by_semester.values():
        found_types.update(types)
    for control_type in found_types:
        hours_by_type[control_type] = 0
    moved_from_by_type: dict[int, list[str]] = defaultdict(list)
    moved_by_field: dict[str, int] = {}
    if attestation_total > 0:
        # Часы указаны в плане — перенос из занятий не применяется.
        semester_hours = {
            semester.number: int(semester.attestation_hours or 0)
            for semester in discipline.semesters
        }
        if sum(semester_hours.values()) == attestation_total:
            # Часы семестров сходятся с общим количеством — распределяем по семестрам.
            for number, hours in semester_hours.items():
                semester_types = sorted(types_by_semester.get(number, set()))
                if not semester_types or hours <= 0:
                    continue
                share, extra = divmod(hours, len(semester_types))
                for position, control_type in enumerate(semester_types):
                    hours_by_type[control_type] += share + (1 if position < extra else 0)
        else:
            ordered_types = sorted(found_types)
            if ordered_types:
                share, extra = divmod(attestation_total, len(ordered_types))
                for position, control_type in enumerate(ordered_types):
                    hours_by_type[control_type] += share + (1 if position < extra else 0)
    else:
        # Часов аттестации в плане не указано: последняя лекция семестра
        # с дифференцированным зачетом идет в счет диф зачета.
        moved_by_field = _diff_credit_sources(discipline, controls, mandatory_diff_credits)
        moved_total = sum(moved_by_field.values())
        if moved_total > 0 and DIFF_CREDIT_CONTROL_TYPE in found_types:
            hours_by_type[DIFF_CREDIT_CONTROL_TYPE] += moved_total
            moved_from_by_type[DIFF_CREDIT_CONTROL_TYPE] = [
                _DIFF_CREDIT_SOURCE_LABELS[field]
                for field in _DIFF_CREDIT_SOURCE_FIELDS
                if field in moved_by_field
            ]

    rows = [
        {
            "key": f"attestation_{control_type}",
            "label": f"Промежуточная аттестация ({_attestation_type_label(control_type)})",
            "hours": hours_by_type[control_type],
            "moved_from": moved_from_by_type.get(control_type, []),
        }
        for control_type in ATTESTATION_CONTROL_TYPES
        if control_type in hours_by_type
    ]
    return rows, moved_by_field


def _hour_defaults(discipline: Discipline) -> dict[str, Any]:
    """Часы по умолчанию из учебного плана и правила практической подготовки.

    Часы хранятся как в учебном плане; разбивку аттестации по типам и перенос
    последней лекции в дифференцированный зачет делает `_read_hours` —
    так переключатель плана применяется к существующим программам.
    """
    rows: list[dict[str, Any]] = []
    for key, field in _DISCIPLINE_HOUR_FIELDS.items():
        if key == "mandatory":
            continue
        value = getattr(discipline, field, None)
        if value is None or int(value) == 0:
            continue
        label = HOUR_COMPONENT_LABELS.get(key)
        if label is None:
            continue
        rows.append(
            {
                "key": key,
                "label": label,
                "hours": int(value),
            }
        )
    return {
        "total_max": int(discipline.total_hours or 0),
        "practical_components": list(DEFAULT_PRACTICAL_COMPONENTS),
        "attestation_type": None,
        "rows": rows,
    }


def _hour_row_rank(key: str) -> int:
    """Единый порядок строк часов; аттестация всегда последняя."""
    order = (
        "theory",
        "practice",
        "lab",
        "course_project",
        "consultations",
        "self_study",
        "attestation",
    )
    return order.index(key) if key in order else len(order)


def _normalize_hours(hours: dict[str, Any]) -> dict[str, Any]:
    """Строки часов приводятся к единому порядку; аттестация всегда последняя."""
    rows = [dict(row) for row in hours.get("rows", []) if isinstance(row, dict)]
    rows.sort(key=lambda row: _hour_row_rank(str(row.get("key"))))
    return {
        "total_max": int(hours.get("total_max", 0)),
        "practical_components": list(hours.get("practical_components", [])),
        "attestation_type": hours.get("attestation_type"),
        "rows": rows,
    }


def _hours_row(key: str, label: str, hours: int) -> dict[str, Any]:
    return {"key": key, "label": label, "hours": hours}


_THEME_ENTRY_LABELS: dict[str, str] = {
    THEME_ENTRY_CONTENT: "Содержание",
    THEME_ENTRY_LECTURE: "Лекционное занятие",
    THEME_ENTRY_PRACTICE: "Практическая работа",
    THEME_ENTRY_LAB: "Лабораторная работа",
    THEME_ENTRY_INDIVIDUAL_PROJECT: "Индивидуальный проект",
    THEME_ENTRY_SELF_STUDY: "Самостоятельная работа",
}

_COURSE_PROJECT_LABELS: dict[str | None, str] = {
    "проект": "Курсовой проект",
    "работа": "Курсовая работа",
    None: "Курсовое проектирование",
}


def _ordered_sections(work_program: WorkProgram) -> list[WorkProgramSection]:
    return sorted(work_program.sections, key=lambda section: (section.semester, section.position))


def _ordered_themes(section: WorkProgramSection) -> list[WorkProgramTheme]:
    return sorted(section.themes, key=lambda theme: theme.position)


def _ordered_entries(theme: WorkProgramTheme) -> list[WorkProgramThemeEntry]:
    return sorted(theme.entries, key=lambda entry: entry.position)


def _theme_hours(theme: WorkProgramTheme) -> int:
    """Часы темы: строка «Содержание» плюс часы всех записей."""
    return int(theme.total_hours or 0) + sum(int(entry.hours or 0) for entry in theme.entries)


def _section_weight(section: SectionWrite | WorkProgramSection) -> int:
    """Часы раздела для распределения по семестрам."""
    themes: Any = section.themes
    return sum(
        int(getattr(theme, "total_hours", 0) or 0)
        + sum(int(getattr(entry, "hours", 0) or 0) for entry in (theme.entries or []))
        for theme in themes
    )


def _assign_semesters(sections: list[SectionWrite], semesters: list[tuple[int, int]]) -> None:
    """Распределить темы примерной по семестрам дисциплины.

    Темы идут в исходном порядке, а семестры назначаются так, чтобы часовая
    нагрузка распределилась по возможности равномерно: доля семестра
    пропорциональна его часам в учебном плане. Когда граница семестров
    проходит внутри раздела, раздел делится на части с тем же названием.
    Если в примерной семестров больше, чем в дисциплине, соседние темы
    объединяются в один семестр.
    """
    if not semesters:
        return
    total_weight = sum(_theme_weight(theme) for section in sections for theme in section.themes)
    total_limit = sum(max(hours, 0) for _, hours in semesters)
    if total_limit > 0:
        shares = [max(hours, 0) / total_limit * total_weight for _, hours in semesters]
    else:
        shares = [total_weight / len(semesters)] * len(semesters)

    result: list[SectionWrite] = []
    semester_index = 0
    accumulated = 0.0
    part_themes: list[ThemeWrite] = []
    part_title: str | None = None

    def flush() -> None:
        nonlocal part_themes, part_title
        if part_themes and part_title is not None:
            result.append(
                SectionWrite(
                    semester=semesters[semester_index][0],
                    title=part_title,
                    themes=part_themes,
                )
            )
        part_themes = []
        part_title = None

    for section in sections:
        if not section.themes:
            flush()
            result.append(
                SectionWrite(semester=semesters[semester_index][0], title=section.title, themes=[])
            )
            continue
        for theme in section.themes:
            weight = _theme_weight(theme)
            # Доля текущего семестра набрана — переходим к следующему
            # (раздел при необходимости делится на части).
            if (
                accumulated > 0
                and accumulated + weight > shares[semester_index] + 0.5
                and semester_index < len(semesters) - 1
            ):
                flush()
                semester_index += 1
                accumulated = 0.0
            if part_title is None:
                part_title = section.title
            part_themes.append(theme)
            accumulated += weight
        # Граница раздела: часть закрывается, чтобы темы следующего раздела
        # не склеивались с текущим.
        flush()

    sections[:] = result


def _section_hours(section: WorkProgramSection) -> dict[str, int | bool]:
    themes = _ordered_themes(section)
    entries = [entry for theme in themes for entry in _ordered_entries(theme)]
    practical = sum(
        int(entry.hours or 0)
        for entry in entries
        if entry.kind in (THEME_ENTRY_PRACTICE, THEME_ENTRY_LAB)
    )
    self_study = sum(
        int(entry.hours or 0)
        for entry in entries
        if entry.kind in (THEME_ENTRY_SELF_STUDY, THEME_ENTRY_INDIVIDUAL_PROJECT)
    )
    return {
        "total": sum(_theme_hours(theme) for theme in themes),
        "practical": practical,
        "self_study": self_study,
        "has_practical_lab": practical > 0,
    }


def _numbering(
    work_program: WorkProgram,
) -> tuple[dict[uuid.UUID, str], dict[uuid.UUID, str]]:
    """Номера тем (раздел.тема) и подписи записей с общими счётчиками работ."""
    section_numbers: dict[uuid.UUID, str] = {}
    entry_labels: dict[uuid.UUID, str] = {}
    practice_number = 0
    lab_number = 0
    for section_index, section in enumerate(_ordered_sections(work_program), start=1):
        for theme_index, theme in enumerate(_ordered_themes(section), start=1):
            section_numbers[theme.id] = f"{section_index}.{theme_index}"
            for entry in _ordered_entries(theme):
                if entry.kind == THEME_ENTRY_PRACTICE:
                    practice_number += 1
                    entry_labels[entry.id] = f"Практическая работа {practice_number}"
                elif entry.kind == THEME_ENTRY_LAB:
                    lab_number += 1
                    entry_labels[entry.id] = f"Лабораторная работа {lab_number}"
                else:
                    entry_labels[entry.id] = _THEME_ENTRY_LABELS.get(
                        entry.kind, _THEME_ENTRY_LABELS[THEME_ENTRY_CONTENT]
                    )
    return section_numbers, entry_labels


def _remaining_hours(hours: HoursRead) -> list[tuple[str, str, int]]:
    """Оставшиеся часы семестра: курсовое проектирование, консультации, аттестация.

    Аттестация разбивается по типам из учебного плана, если он указан.
    """
    by_key = {row.key: int(row.hours or 0) for row in hours.rows}
    result: list[tuple[str, str, int]] = []
    course_project = by_key.get("course_project", 0)
    if course_project > 0:
        label = _COURSE_PROJECT_LABELS.get(hours.attestation_type, "Курсовое проектирование")
        result.append(("course_project", label, course_project))
    consultations = by_key.get("consultations", 0)
    if consultations > 0:
        result.append(("consultations", "Консультации", consultations))
    if hours.attestation_rows:
        for row in hours.attestation_rows:
            if row.hours > 0:
                result.append((row.key, row.label, row.hours))
        return result
    attestation = by_key.get("attestation", 0)
    if attestation > 0:
        result.append(("attestation", "Промежуточная аттестация", attestation))
    return result


def _hours_context_rows(hours: HoursRead) -> list[dict[str, Any]]:
    """Строки часов для документа: аттестация разбивается по типам из плана.

    Служебный признак `moved_from` в документ не попадает.
    """
    rows: list[dict[str, Any]] = []
    for row in sorted(hours.rows, key=lambda item: _hour_row_rank(item.key)):
        if row.hours <= 0:
            continue
        if row.key == "attestation" and hours.attestation_rows:
            rows.extend(
                item.model_dump(exclude={"moved_from"})
                for item in hours.attestation_rows
                if item.hours > 0
            )
        else:
            rows.append(row.model_dump(exclude={"moved_from"}))
    return rows


def _thematic_totals(work_program: WorkProgram, hours: HoursRead) -> tuple[int, int]:
    """Часы тем и оставшихся видов работ."""
    themes_total = sum(
        _theme_hours(theme)
        for section in _ordered_sections(work_program)
        for theme in section.themes
    )
    remaining_total = sum(item[2] for item in _remaining_hours(hours))
    return themes_total, remaining_total


_DOCX_WORK_LABEL_RE = re.compile(r"^(Практическая|Лабораторная) работа (\d+)$")


def _docx_entry_row(
    entry: WorkProgramThemeEntry, labels: dict[uuid.UUID, str]
) -> dict[str, object]:
    """Строка занятия: подпись вида и название в столбце содержания.

    Лекционные и самостоятельные занятия идут без приписки — только название.
    Работы нумеруются с «№» и точкой: «Практическая работа №1.».
    """
    label = labels.get(entry.id, "")
    if entry.kind in (THEME_ENTRY_LECTURE, THEME_ENTRY_SELF_STUDY, THEME_ENTRY_INDIVIDUAL_PROJECT):
        text = entry.title or ""
    else:
        if match := _DOCX_WORK_LABEL_RE.match(label):
            label = f"{match.group(1)} работа №{match.group(2)}."
        text = f"{label} {entry.title or ''}".strip()
    return {
        "name": "",
        "content": text,
        "total_hours": int(entry.hours or 0),
        "competencies": "",
        "vmerge": "continue",
    }


def _attestation_type_from_controls(controls: list[DisciplineControl]) -> str | None:
    types = {control.control_type for control in controls}
    if 4 in types:
        return "проект"
    if 5 in types:
        return "работа"
    return None


class WorkProgramService:
    """Ведёт черновик по этапам и генерирует итоговые файлы."""

    def __init__(
        self,
        session: AsyncSession,
        files: StoredFileService,
        renderer: DocxTemplateRenderer,
        converter: PdfConverter,
    ) -> None:
        self._session = session
        self._files = files
        self._renderer = renderer
        self._converter = converter
        self._plans = EducationalPlanRepository(session)
        self._work_programs = WorkProgramRepository(session)
        self._auditoriums = AuditoriumRepository(session)
        self._auditorium_groups = AuditoriumGroupRepository(session)
        self._publications = PublicationRepository(session)
        self._samples = SampleProgramRepository(session)
        self._settings = WorkProgramSettingsRepository(session)
        self._competencies = CompetencyRepository(session)
        self._disciplines = PlanEntityRepository(
            session,
            Discipline,
            lambda plan_id: Discipline.plan_id == plan_id,
            Discipline.position,
            Discipline.position,
        )
        self._semesters = PlanEntityRepository(
            session,
            DisciplineSemester,
            lambda discipline_id: DisciplineSemester.discipline_id == discipline_id,
            DisciplineSemester.number,
        )
        self._controls = PlanEntityRepository(
            session,
            DisciplineControl,
            lambda discipline_id: DisciplineControl.discipline_id == discipline_id,
            DisciplineControl.id,
        )
        self._specialties = SpecialtyDepartmentRepository(session)
        self._departments = DepartmentRepository(session)
        self._college_profile = CollegeProfileRepository(session)
        self._positions = PositionRepository(session)
        self._users = UserRepository(session)

    # ------------------------------------------------------------------ доступ

    @staticmethod
    def _is_privileged(user: User) -> bool:
        return user.is_superuser or user.role.code in _PRIVILEGED_ROLE_CODES

    async def _load(
        self,
        work_program_id: uuid.UUID,
        user: User,
        *,
        write: bool = False,
        action: str = "Редактировать",
    ) -> WorkProgram:
        work_program = await self._work_programs.get_by_id(work_program_id)
        if work_program is None:
            raise NotFoundError("Рабочая программа не найдена")
        if work_program.created_by_id != user.id and not self._is_privileged(user):
            if write:
                raise ForbiddenError(f"{action} можно только свою рабочую программу")
            raise ForbiddenError("Нет доступа к этой рабочей программе")
        return work_program

    # ------------------------------------------------------------------ создание

    async def create(self, payload: WorkProgramCreate, author: User) -> WorkProgram:
        plan = await self._plans.get_by_id(payload.plan_id)
        if plan is None:
            raise NotFoundError("Учебный план не найден")
        discipline = await self._disciplines.get_by_id(payload.discipline_id)
        if discipline is None:
            raise NotFoundError("Дисциплина не найдена")
        if discipline.plan_id != plan.id:
            raise ValidationError("Дисциплина не принадлежит выбранному учебному плану")
        if await self._work_programs.exists_for_discipline(plan.id, discipline.id):
            raise ValidationError("Рабочая программа по этой дисциплине уже создана")

        controls = await self._controls.list_by_owner(discipline.id, 0, 100)
        hours = _hour_defaults(discipline)
        hours["attestation_type"] = _attestation_type_from_controls(controls)
        settings = await self._settings.get()
        if settings is not None:
            hours["practical_components"] = list(settings.practical_components)

        work_program = WorkProgram(
            plan_id=plan.id,
            discipline_id=discipline.id,
            created_by_id=author.id,
            year_begin=plan.year_begin,
            group_name=payload.group_name or plan.group_name,
            current_step=1,
            is_completed=False,
            verified=False,
            hours=hours,
            auditorium_ids=[],
        )
        await self._work_programs.add(work_program)
        await self._session.commit()
        created = await self.get(work_program.id, author)
        # Фиксируем ответственных лиц текстом, чтобы дальнейшие изменения
        # справочников не переписывали уже созданную программу.
        created.responsible = [
            {"label": person.label, "full_name": person.linked_full_name}
            for person in await self._linked_responsible(created)
        ]
        await self._session.commit()
        # После коммита объект просрочен — возвращаем заново загруженную программу.
        return await self.get(work_program.id, author)

    # ------------------------------------------------------------------ чтение

    async def get(self, work_program_id: uuid.UUID, user: User) -> WorkProgram:
        return await self._load(work_program_id, user)

    async def list_read(
        self, user: User, *, only_own: bool, skip: int, limit: int
    ) -> tuple[list[WorkProgramRead], int]:
        if not self._is_privileged(user):
            only_own = True
        items = await self._work_programs.list_all(
            only_own=only_own, user_id=user.id, skip=skip, limit=limit
        )
        total = await self._work_programs.count(only_own=only_own, user_id=user.id)
        return [self.to_read(item) for item in items], total

    async def available_disciplines(
        self, plan_id: uuid.UUID, user: User
    ) -> list[AvailableDisciplineRead]:
        plan = await self._plans.get_by_id(plan_id)
        if plan is None:
            raise NotFoundError("Учебный план не найден")
        created = await self._work_programs.created_discipline_ids(plan_id)
        disciplines = await self._disciplines.list_by_owner(plan_id, 0, 1000)
        return [
            AvailableDisciplineRead(
                id=discipline.id,
                plan_id=discipline.plan_id,
                index=discipline.index,
                name=discipline.name,
                total_hours=discipline.total_hours,
            )
            for discipline in disciplines
            if discipline.id not in created
        ]

    # ------------------------------------------------------------------ удаление

    async def delete(self, work_program_id: uuid.UUID, user: User) -> None:
        work_program = await self._load(work_program_id, user, write=True, action="Удалять")
        file_ids = (work_program.docx_file_id, work_program.pdf_file_id)
        await self._session.delete(work_program)
        await self._session.flush()
        await self._session.commit()
        # Сгенерированные файлы чистим после коммита — по образцу удаления учебного плана.
        for file_id in file_ids:
            if file_id is not None:
                await self._files.delete(file_id)

    # ------------------------------------------------------------------ обновление

    async def update(
        self, work_program_id: uuid.UUID, payload: WorkProgramUpdate, user: User
    ) -> WorkProgram:
        work_program = await self._load(work_program_id, user, write=True)
        fields_set = payload.model_fields_set

        if "group_name" in fields_set:
            work_program.group_name = payload.group_name
        if "verified" in fields_set and payload.verified is not None:
            work_program.verified = payload.verified
        if "sample_program_id" in fields_set:
            if payload.sample_program_id is None:
                work_program.sample_program_id = None
            else:
                sample = await self._samples.get_by_id(payload.sample_program_id)
                if sample is None:
                    raise NotFoundError("Примерная рабочая программа не найдена")
                work_program.sample_program_id = sample.id
        if payload.hours is not None:
            work_program.hours = _normalize_hours(self._hours_payload(payload.hours))
        if payload.competency_rows is not None:
            await self._replace_competency_rows(work_program, payload.competency_rows)
        if payload.sections is not None:
            await self._replace_sections(work_program, payload.sections)
        if payload.auditorium_ids is not None:
            work_program.auditorium_ids = await self._resolve_auditorium_ids(
                work_program.plan_id, payload.auditorium_ids
            )
        if payload.editions is not None:
            await self._replace_editions(work_program, payload.editions)
        if payload.assessment_rows is not None:
            await self._replace_assessment_rows(work_program, payload.assessment_rows)
        if payload.responsible is not None:
            work_program.responsible = await self._merge_responsible(
                work_program, payload.responsible
            )

        await self._clear_generated_files(work_program)

        await self._session.commit()
        return await self.get(work_program.id, user)

    async def _resolve_auditorium_ids(
        self, plan_id: uuid.UUID, auditorium_ids: list[uuid.UUID]
    ) -> list[str]:
        """Проверить, что выбранные аудитории принадлежат плану, и сохранить их порядок."""
        if not auditorium_ids:
            return []
        plan_auditoriums = await self._auditoriums.list_by_owner(plan_id, 0, 1000)
        available = {auditorium.id for auditorium in plan_auditoriums}
        if any(item not in available for item in auditorium_ids):
            raise ValidationError("Аудитория не принадлежит выбранному учебному плану")
        return [str(item) for item in auditorium_ids]

    async def _replace_editions(self, work_program: WorkProgram, rows: list[Any]) -> None:
        """Заменить прикреплённые источники, их даты обращения и категории."""
        publication_ids: list[uuid.UUID] = []
        seen: set[uuid.UUID] = set()
        for row in rows:
            if row.publication_id not in seen:
                seen.add(row.publication_id)
                publication_ids.append(row.publication_id)
        publications = await self._publications.list_by_ids(publication_ids)
        if len(publications) != len(publication_ids):
            raise ValidationError("Выбранный источник отсутствует в справочнике изданий")

        work_program.editions.clear()
        await self._session.flush()
        for position, row in enumerate(rows):
            work_program.editions.append(
                WorkProgramEdition(
                    publication_id=row.publication_id,
                    position=position,
                    access_date=row.access_date,
                    category=row.category,
                )
            )
        await self._session.flush()

    def _category_editions(self, work_program: WorkProgram, category: str) -> list[Any]:
        """Прикреплённые источники одной категории в порядке прикрепления."""
        return [row for row in work_program.editions if row.category == category]

    async def _edition_lines(self, work_program: WorkProgram, category: str) -> list[str]:
        """Строки списка литературы одной категории: отсортированный и пронумерованный перечень.

        Порядок по ГОСТ: нормативные документы → отечественные →
        зарубежные → интернет-ресурсы, внутри раздела — по описанию.
        Дата обращения электронных источников берётся из рабочей программы.
        Каждая категория нумеруется отдельно: основной список — с 1,
        дополнительные источники — своя нумерация в своей главе.
        """
        rows = self._category_editions(work_program, category)
        publications = await self._publications.list_by_ids([row.publication_id for row in rows])
        dates = {row.publication_id: row.access_date for row in rows}
        lines: list[str] = []
        for index, publication in enumerate(sort_publications(publications), start=1):
            lines.append(f"{index}. {build_reference(publication, dates.get(publication.id))}")
        return lines

    def _hours_payload(self, payload: HoursUpdate) -> dict[str, Any]:
        return {
            "total_max": payload.total_max,
            "practical_components": list(payload.practical_components),
            "attestation_type": payload.attestation_type,
            "rows": [_hours_row(row.key, row.label, row.hours) for row in payload.rows],
        }

    async def _replace_competency_rows(self, work_program: WorkProgram, rows: list[Any]) -> None:
        competencies = await self._competencies.list_for_discipline(work_program.discipline_id)
        allowed = {item.id for item in competencies}
        unknown = {row.competency_id for row in rows if row.competency_id not in allowed}
        if unknown:
            raise ValidationError("Компетенция не относится к выбранной дисциплине")
        work_program.competency_rows.clear()
        await self._session.flush()
        for position, row in enumerate(rows):
            work_program.competency_rows.append(
                WorkProgramCompetencyRow(
                    competency_id=row.competency_id,
                    kind=row.kind,
                    text=row.text,
                    position=position,
                )
            )
        await self._session.flush()

    async def _replace_sections(self, work_program: WorkProgram, rows: list[Any]) -> None:
        work_program.sections.clear()
        await self._session.flush()
        for section_position, section_row in enumerate(rows):
            section = WorkProgramSection(
                id=uuid.uuid4(),
                work_program_id=work_program.id,
                semester=section_row.semester,
                title=section_row.title,
                position=section_position,
            )
            work_program.sections.append(section)
            for theme_position, theme_row in enumerate(section_row.themes):
                theme = WorkProgramTheme(
                    id=uuid.uuid4(),
                    work_program_id=work_program.id,
                    semester=section_row.semester,
                    title=theme_row.title,
                    content=theme_row.content,
                    total_hours=theme_row.total_hours,
                    competency_codes=theme_row.competency_codes,
                    position=theme_position,
                )
                section.themes.append(theme)
                for entry_position, entry_row in enumerate(theme_row.entries):
                    theme.entries.append(
                        WorkProgramThemeEntry(
                            id=uuid.uuid4(),
                            kind=entry_row.kind,
                            title=entry_row.title,
                            hours=entry_row.hours,
                            position=entry_position,
                        )
                    )
        await self._session.flush()

    async def _replace_assessment_rows(self, work_program: WorkProgram, rows: list[Any]) -> None:
        work_program.assessment_rows.clear()
        await self._session.flush()
        for position, row in enumerate(rows):
            work_program.assessment_rows.append(
                WorkProgramAssessmentRow(
                    section=row.section,
                    column=row.column,
                    text=row.text,
                    position=position,
                )
            )
        await self._session.flush()

    async def _clear_generated_files(self, work_program: WorkProgram) -> bool:
        """Удаляет сгенерированные DOCX/PDF, если они есть. Возвращает True при очистке."""
        cleared = False
        for attr in ("docx_file_id", "pdf_file_id"):
            file_id = getattr(work_program, attr)
            if file_id is None:
                continue
            await self._files.delete(file_id)
            setattr(work_program, attr, None)
            cleared = True
        if cleared:
            work_program.is_completed = False
        return cleared

    # ------------------------------------------------------------------ этапы

    async def advance(self, work_program_id: uuid.UUID, step: int, user: User) -> WorkProgram:
        # Пока ИИ обрабатывает загруженный файл, продвигаться нельзя:
        # данные примерной программы ещё не перенесены.
        if await self._samples.has_processing_for_user(user.id):
            raise ValidationError("Дождитесь окончания обработки загруженных примерных программ ИИ")
        work_program = await self._load(work_program_id, user, write=True)
        if step != work_program.current_step:
            raise ValidationError(f"Сейчас доступен этап {work_program.current_step}, а не {step}")
        errors = await self._validate_step(work_program, step)
        if errors:
            raise ValidationError(errors[0].message)
        if step < MAX_STEP:
            work_program.current_step = step + 1
            await self._clear_generated_files(work_program)
            await self._session.commit()
        return await self.get(work_program.id, user)

    async def _validate_step(
        self, work_program: WorkProgram, step: int
    ) -> list[ValidationItemRead]:
        items = await self._validate(work_program)
        return [item for item in items if item.step == step]

    async def _validate(
        self, work_program: WorkProgram, *, for_generation: bool = False
    ) -> list[ValidationItemRead]:
        errors: list[ValidationItemRead] = []
        controls = await self._controls.list_by_owner(work_program.discipline_id, 0, 100)
        hours = await self._read_hours(work_program, controls)
        discipline = work_program.discipline
        plan = await self._plans.get_by_id(work_program.plan_id)
        mandatory_diff_credits = bool(plan.mandatory_diff_credits) if plan is not None else True

        if not (work_program.group_name or "").strip():
            errors.append(ValidationItemRead(step=1, message="Не указана группа"))

        if hours.total_max <= 0:
            errors.append(
                ValidationItemRead(
                    step=4,
                    message="Максимальное количество часов должно быть больше нуля",
                )
            )
        if discipline.total_hours is not None and hours.total_max > int(discipline.total_hours):
            errors.append(
                ValidationItemRead(
                    step=4,
                    message=(
                        "Часы дисциплины превышают учебный план: "
                        f"{hours.total_max} из {discipline.total_hours}"
                    ),
                )
            )
        if hours.practice_total > hours.total_max:
            errors.append(
                ValidationItemRead(
                    step=4,
                    message="Практическая подготовка не может превышать общий объём часов",
                )
            )
        course_project = next((row for row in hours.rows if row.key == "course_project"), None)
        if (
            course_project is not None
            and course_project.hours > 0
            and hours.attestation_type is None
        ):
            errors.append(
                ValidationItemRead(
                    step=4,
                    message=(
                        "Укажите вид работы для курсового проектирования: "
                        "курсовой проект или курсовая работа"
                    ),
                )
            )

        semester_limits = self._semester_limits(work_program, controls, mandatory_diff_credits)
        semester_totals: dict[int, int] = defaultdict(int)
        for section in _ordered_sections(work_program):
            semester_totals[section.semester] += int(_section_hours(section)["total"])
            if section.semester not in semester_limits:
                errors.append(
                    ValidationItemRead(
                        step=5,
                        message=f"Семестр {section.semester} отсутствует в учебном плане",
                    )
                )
        for semester, total in sorted(semester_totals.items()):
            limit = semester_limits.get(semester)
            if limit is None:
                continue
            if limit > 0 and total > limit:
                errors.append(
                    ValidationItemRead(
                        step=5,
                        message=(
                            f"Семестр {semester}: указано {total} ч, а в учебном плане {limit} ч"
                        ),
                    )
                )
        themes_total, remaining_total = _thematic_totals(work_program, hours)
        specified_total = themes_total + remaining_total
        if specified_total > hours.total_max:
            errors.append(
                ValidationItemRead(
                    step=5,
                    message=(
                        f"Тематический план: {specified_total} ч, "
                        f"а максимум по дисциплине {hours.total_max} ч"
                    ),
                )
            )
        if for_generation and specified_total != hours.total_max:
            difference = hours.total_max - specified_total
            if difference > 0:
                message = (
                    f"Тематический план: не хватает {difference} ч "
                    f"({specified_total} из {hours.total_max} ч)"
                )
            else:
                message = (
                    f"Тематический план: лишние {-difference} ч "
                    f"({specified_total} из {hours.total_max} ч)"
                )
            errors.append(ValidationItemRead(step=5, message=message))
        for section in _ordered_sections(work_program):
            for theme in _ordered_themes(section):
                if not theme.title.strip():
                    errors.append(
                        ValidationItemRead(step=5, message="У каждой темы должно быть название")
                    )

        if not work_program.auditorium_ids:
            errors.append(
                ValidationItemRead(
                    step=6,
                    message="Выберите хотя бы одну аудиторию из учебного плана",
                )
            )

        if not self._category_editions(work_program, EDITION_CATEGORY_MAIN):
            errors.append(
                ValidationItemRead(
                    step=7,
                    message="Выберите хотя бы одно издание из справочника",
                )
            )
        # Даты обращения нужны у электронных источников в обеих категориях.
        publications = (
            await self._publications.list_by_ids(
                [row.publication_id for row in work_program.editions]
            )
            if work_program.editions
            else []
        )
        electronic = {
            publication.id: publication.title
            for publication in publications
            if publication.kind == "electronic"
        }
        for row in work_program.editions:
            if row.access_date is None and row.publication_id in electronic:
                errors.append(
                    ValidationItemRead(
                        step=7,
                        message=(
                            f"Укажите дату обращения для источника "
                            f"«{electronic[row.publication_id]}»"
                        ),
                    )
                )

        for assessment_section, label in (
            (ASSESSMENT_SECTION_SKILLS, "умений"),
            (ASSESSMENT_SECTION_KNOWLEDGE, "знаний"),
        ):
            for column, column_label in (
                ("result", "результаты обучения"),
                ("criteria", "критерии оценки"),
                ("method", "методы оценки"),
            ):
                if not any(
                    row.section == assessment_section and row.column == column
                    for row in work_program.assessment_rows
                ):
                    errors.append(
                        ValidationItemRead(
                            step=8,
                            message=f"Заполните {column_label} для {label}",
                        )
                    )
        return errors

    def _semester_limits(
        self,
        work_program: WorkProgram,
        controls: list[DisciplineControl] | None = None,
        mandatory_diff_credits: bool = True,
    ) -> dict[int, int]:
        moves_by_semester: dict[uuid.UUID, dict[str, int]] = {}
        if controls is not None:
            moves_by_semester = _diff_credit_moves_by_semester(
                work_program.discipline, controls, mandatory_diff_credits
            )
        return {
            semester.number: self._semester_limit(semester, moves_by_semester.get(semester.id, {}))
            for semester in work_program.discipline.semesters
        }

    @staticmethod
    def _semester_limit(semester: DisciplineSemester, moved: dict[str, int] | None = None) -> int:
        """Часов лимит для тематического плана.

        «Итого» учебного плана — аудиторные часы; самостоятельная работа и
        индивидуальный проект хранятся отдельно и тоже входят в часы семестра.
        Часы, перенесенные в дифференцированный зачет из других видов работ,
        вычитаются из лимита (они учитываются в аттестации, а не в темах).
        """
        moved = moved or {}
        moved_total = sum(moved.values())
        total = max(0, int(semester.total_hours or 0) - moved_total)
        audited = sum(
            max(0, int(getattr(semester, field) or 0) - int(moved.get(field, 0)))
            for field in ("lecture_hours", "practice_hours", "lab_hours")
        )
        self_study = int(semester.self_study_hours or 0)
        individual_project = int(semester.project_hours or 0)
        known = audited + self_study + individual_project
        if total >= known and total > 0:
            return total
        return max(0, total + self_study + individual_project)

    async def _read_hours(
        self,
        work_program: WorkProgram,
        controls: list[DisciplineControl] | None = None,
    ) -> HoursRead:
        """Часы для UI: все виды работ, включая нулевые значения.

        Аттестация пересчитывается из учебного плана: разбивается по типам
        промежуточной аттестации, а при включенном переключателе «Обязательные
        дифференцированные зачеты» и не указанных в плане часах аттестации
        последняя лекция семестра идет в счет диф зачета.
        """
        data = work_program.hours or {}
        discipline = work_program.discipline
        plan = await self._plans.get_by_id(work_program.plan_id)
        mandatory_diff_credits = bool(plan.mandatory_diff_credits) if plan is not None else True
        if controls is None:
            controls = await self._controls.list_by_owner(work_program.discipline_id, 0, 100)
        attestation_type = data.get("attestation_type")
        attestation_type = attestation_type if attestation_type in ("проект", "работа") else None
        defaults = _hour_defaults(discipline)
        raw_rows = data.get("rows")
        stored: dict[str, int] = {}
        if isinstance(raw_rows, list):
            for row in raw_rows:
                if isinstance(row, dict) and str(row.get("key", "")):
                    stored[str(row.get("key"))] = int(row.get("hours", 0))
        if not stored:
            stored = {str(row["key"]): int(row["hours"]) for row in defaults["rows"]}
        # Итог аттестации: значение из учебного плана; если план часов не указывает,
        # берутся часы занятий, перешедшие в диф зачет.
        discipline_attestation = int(discipline.attestation_hours or 0)
        if discipline_attestation > 0:
            attestation_total = discipline_attestation
            attestation_raw, moved_by_field = _attestation_split(
                discipline, controls, mandatory_diff_credits, attestation_total
            )
        else:
            attestation_raw, moved_by_field = _attestation_split(
                discipline, controls, mandatory_diff_credits, 0
            )
            moved_total = sum(moved_by_field.values())
            attestation_total = max(int(stored.get("attestation", 0) or 0), moved_total)
            if attestation_total > moved_total:
                # Сохранённые пользователем часы аттестации приоритетнее переноса.
                attestation_raw, moved_by_field = _attestation_split(
                    discipline, controls, mandatory_diff_credits, attestation_total
                )
        attestation_rows = [HoursRowRead(**row) for row in attestation_raw]
        rows: list[HoursRowRead] = []
        for key in HOUR_COMPONENT_CODES:
            if key == "mandatory":
                continue
            label = HOUR_COMPONENT_LABELS.get(key)
            if label is None:
                continue
            field = _DISCIPLINE_HOUR_FIELDS.get(key)
            fallback = getattr(discipline, field, 0) if field else 0
            hours_value = stored.get(key, int(fallback or 0))
            if key == "attestation":
                hours_value = attestation_total
            elif key == "theory":
                # Лекционные часы, перешедшие в диф зачет, уходят из теории.
                moved = moved_by_field.get("lecture_hours", 0)
                if moved > 0:
                    hours_value = max(0, int(fallback or 0) - moved)
            elif field in ("practice_hours", "lab_hours"):
                # Часы, перешедшие в диф зачет, уходят из своего источника.
                moved = moved_by_field.get(field, 0)
                if moved > 0:
                    hours_value = max(0, int(fallback or 0) - moved)
            if key == "course_project":
                label = _COURSE_PROJECT_LABELS.get(attestation_type, label)
            rows.append(HoursRowRead(key=key, label=label, hours=int(hours_value)))
        components = data.get("practical_components")
        practical_components = (
            [str(item) for item in components]
            if isinstance(components, list)
            else list(DEFAULT_PRACTICAL_COMPONENTS)
        )
        practice_total = sum(row.hours for row in rows if row.key in set(practical_components))
        return HoursRead(
            total_max=int(data.get("total_max", defaults["total_max"])),
            practice_total=practice_total,
            practical_components=practical_components,
            attestation_type=attestation_type,
            mandatory_diff_credits=mandatory_diff_credits,
            rows=rows,
            attestation_rows=attestation_rows,
        )

    # ------------------------------------------------------------------ примерные программы

    async def list_samples(
        self,
        *,
        discipline_code: str | None = None,
        discipline_name: str | None = None,
        search: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple[list[SampleProgramRead], int]:
        items, total = await self._samples.list_for_discipline(
            discipline_code=discipline_code,
            discipline_name=discipline_name,
            search=search,
            skip=skip,
            limit=limit,
        )
        return [self.sample_read(item) for item in items], total

    async def list_samples_for_work_program(
        self, work_program_id: uuid.UUID, user: User, *, search: str | None, skip: int, limit: int
    ) -> tuple[list[SampleProgramRead], int]:
        """Примерные программы для РП: все записи, соответствующие дисциплине и специальности.

        Показываются:
        - файлы, загруженные в этой РП (в том числе обрабатываемые и ошибочные);
        - файлы, загруженные в других РП, но содержащие программу, которая
          совпала по дисциплине и специальности этой рабочей программы.
        """
        work_program = await self._load(work_program_id, user)
        discipline = work_program.discipline
        context = {
            "discipline_code": discipline.index,
            "discipline_name": discipline.name,
            "spec_code": work_program.plan.spec_code,
        }
        items = await self._samples.list_all(search=search)
        relevant = [
            sample
            for sample in items
            if self._sample_relevant(
                sample,
                discipline=discipline,
                spec_code=context["spec_code"],
                user=user,
            )
        ]
        page = relevant[skip : skip + limit]
        return [self.sample_read(item, context=context) for item in page], len(relevant)

    @staticmethod
    def _sample_relevant(
        sample: SampleProgram,
        *,
        discipline: Discipline,
        spec_code: str | None,
        user: User,
    ) -> bool:
        # Файлы в обработке или с ошибкой не привязаны к дисциплине — их видит
        # только загрузивший пользователь, чтобы дождаться результат или удалить.
        if sample.status != SAMPLE_STATUS_READY:
            return sample.created_by_id == user.id
        # Готовые записи показываются по совпадению извлечённой программы
        # с дисциплиной и специальностью этой рабочей программы.
        return any(
            _content_matches(
                content,
                discipline_code=discipline.index,
                discipline_name=discipline.name,
                spec_code=spec_code,
            )
            for content in sample.contents
        )

    async def upload_sample(
        self,
        work_program_id: uuid.UUID,
        user: User,
        *,
        file_name: str,
        content: bytes,
        content_type: str | None,
    ) -> SampleProgram:
        # Загружать можно в любую свою (или менеджерскую) рабочую программу,
        # но сама запись примерной от неё не зависит.
        await self._load(work_program_id, user, write=True)
        if not content:
            raise ValidationError("Файл пустой")
        if len(content) > _MAX_SAMPLE_SIZE:
            raise ValidationError("Файл больше 30 МБ")

        stored_file = await self._files.save(
            content, file_name, content_type or "application/octet-stream"
        )
        preview_file: StoredFile | None = None
        try:
            if (content_type or "").lower() == PDF_CONTENT_TYPE or file_name.lower().endswith(
                ".pdf"
            ):
                preview_file = stored_file
            else:
                prepared = await self._converter.prepare(content, file_name=file_name)
                preview_file = await self._files.save(
                    prepared.pdf, f"{file_name.rsplit('.', 1)[0]}.pdf", PDF_CONTENT_TYPE
                )
            sample = SampleProgram(
                # Дисциплина и специальность определяются ИИ из содержимого файла,
                # а не берутся из рабочей программы, в которой файл загрузили.
                discipline_code=None,
                discipline_name="",
                file_id=stored_file.id,
                preview_pdf_file_id=(preview_file.id if preview_file is not None else None),
                created_by_id=user.id,
                # Запись создаётся сразу, а ИИ разбирает файл в фоне.
                status="processing",
            )
            await self._samples.add(sample)
            await self._session.commit()
        except Exception:
            await self._files.discard(stored_file)
            if preview_file is not None and preview_file.id != stored_file.id:
                await self._files.discard(preview_file)
            await self._session.rollback()
            raise
        reloaded = await self._samples.get_by_id(sample.id)
        if reloaded is None:
            raise NotFoundError("Примерная рабочая программа не найдена")
        return reloaded

    async def get_sample(
        self, sample_id: uuid.UUID, user: User, *, kind: Literal["file", "preview"]
    ) -> SampleProgram:
        sample = await self._samples.get_by_id(sample_id)
        if sample is None:
            raise NotFoundError("Примерная рабочая программа не найдена")
        return sample

    async def read_sample_file(
        self, sample_id: uuid.UUID, user: User, *, kind: Literal["file", "preview"]
    ) -> tuple[StoredFile, bytes]:
        sample = await self._samples.get_by_id(sample_id)
        if sample is None:
            raise NotFoundError("Примерная рабочая программа не найдена")
        file_id = sample.preview_pdf_file_id if kind == "preview" else sample.file_id
        if file_id is None:
            raise NotFoundError("Файл примерной программы не найден")
        return await self._files.read(file_id)

    async def get_sample_content(self, content_id: uuid.UUID, user: User) -> SampleContentFullRead:
        """Содержимое программы, извлечённое ИИ из файла примерных программ."""
        content = await self._session.get(SampleProgramContent, content_id)
        if content is None:
            raise NotFoundError("Программа из примерной программы не найдена")
        sample = await self._samples.get_by_id(content.sample_program_id)
        if sample is None:
            raise NotFoundError("Примерная рабочая программа не найдена")
        return SampleContentFullRead(
            id=content.id,
            position=content.position,
            discipline_code=content.discipline_code,
            discipline_name=content.discipline_name,
            spec_code=content.spec_code,
            sample_id=sample.id,
            file_name=sample.file.original_name if sample.file else None,
            status=sample.status,
            data=SampleContentData.model_validate(content.data),
        )

    async def delete_sample(self, sample_id: uuid.UUID, user: User) -> None:
        """Удалить примерную программу вместе с файлами и извлечёнными данными.

        Свою запись удаляет автор, чужую — только администратор или менеджер.
        Рабочие программы, выбравшие эту запись, теряют ссылку, но перенесённые
        данные остаются.
        """
        sample = await self._samples.get_by_id(sample_id)
        if sample is None:
            raise NotFoundError("Примерная рабочая программа не найдена")
        if sample.created_by_id != user.id and not self._is_privileged(user):
            raise ForbiddenError("Удалить можно только свою примерную программу")
        file_id = sample.file_id
        preview_id = sample.preview_pdf_file_id
        await self._samples.delete(sample)
        await self._session.commit()
        await self._files.delete(file_id)
        await self._files.delete(preview_id)

    def sample_read(
        self,
        sample: SampleProgram,
        *,
        context: dict[str, str | None] | None = None,
    ) -> SampleProgramRead:
        """Примерная программа для ответа API.

        context — коды и название дисциплины/специальности рабочей программы,
        относительно которой считается совпадение извлечённых ИИ программ.
        """
        contents: list[SampleContentRead] = []
        for content in sample.contents:
            matches = (
                _content_matches(
                    content,
                    discipline_code=context["discipline_code"],
                    discipline_name=context["discipline_name"] or "",
                    spec_code=context["spec_code"],
                )
                if context is not None
                else None
            )
            contents.append(
                SampleContentRead(
                    id=content.id,
                    position=content.position,
                    discipline_code=content.discipline_code,
                    discipline_name=content.discipline_name,
                    spec_code=content.spec_code,
                    matches=matches,
                )
            )
        return SampleProgramRead(
            id=sample.id,
            discipline_code=sample.discipline_code,
            discipline_name=sample.discipline_name,
            status=sample.status,
            ai_error=sample.ai_error,
            spec_code=sample.spec_code,
            file_name=sample.file.original_name if sample.file else None,
            preview_file_name=(
                sample.preview_pdf_file.original_name if sample.preview_pdf_file else None
            ),
            has_preview_pdf=sample.preview_pdf_file_id is not None,
            created_by_id=sample.created_by_id,
            created_by_name=sample.created_by.short_name if sample.created_by else None,
            created_at=sample.created_at,
            contents=contents,
        )

    async def apply_sample_content(
        self, work_program_id: uuid.UUID, content_id: uuid.UUID, user: User
    ) -> WorkProgram:
        """Перенести данные примерной программы в рабочую программу.

        Заменяются умения и знания (по кодам компетенций), разделы и темы,
        оценочные средства и издания. Часы остаются из учебного плана.
        """
        work_program = await self._load(work_program_id, user, write=True)
        content = await self._session.get(SampleProgramContent, content_id)
        if content is None:
            raise NotFoundError("Программа из примерной программы не найдена")
        sample = await self._samples.get_by_id(content.sample_program_id)
        if sample is None:
            raise NotFoundError("Примерная рабочая программа не найдена")
        if sample.status != SAMPLE_STATUS_READY:
            if sample.status == "processing":
                raise ValidationError("Примерная программа ещё обрабатывается ИИ")
            raise ValidationError(sample.ai_error or "Примерная программа обработана с ошибкой")
        if not _content_matches(
            content,
            discipline_code=work_program.discipline.index,
            discipline_name=work_program.discipline.name,
            spec_code=work_program.plan.spec_code,
        ):
            raise ValidationError(
                "Примерная программа не соответствует дисциплине или специальности"
                " этой рабочей программы"
            )
        data = SampleContentData.model_validate(content.data)
        # Семестры из примерной не переносятся буквально: разделы и темы
        # распределяются по всем семестрам дисциплины равномерно по часам.
        plan = await self._plans.get_by_id(work_program.plan_id)
        mandatory_diff_credits = bool(plan.mandatory_diff_credits) if plan is not None else True
        controls = await self._controls.list_by_owner(work_program.discipline_id, 0, 100)
        moves_by_semester = _diff_credit_moves_by_semester(
            work_program.discipline, controls, mandatory_diff_credits
        )
        _assign_semesters(
            data.sections,
            [
                (
                    int(semester.number),
                    self._semester_limit(semester, moves_by_semester.get(semester.id, {})),
                )
                for semester in work_program.discipline.semesters
            ],
        )
        # Номерные префиксы «Раздел 1.», «Тема 1.2.» в названия не переносятся:
        # в рабочей программе нумерация строится автоматически. Скрытые часы
        # «Содержания» тоже не переносятся: у тем с занятиями часы живут
        # только в занятиях, чтобы итоги сходились с видимыми данными.
        for section in data.sections:
            section.title = _strip_plan_prefix(section.title, kind="раздел")
            for theme in section.themes:
                theme.title = _strip_plan_prefix(theme.title, kind="тема")
                if theme.entries:
                    theme.total_hours = 0
        await self._replace_sections(work_program, data.sections)
        await self._replace_sample_competency_rows(work_program, data)
        # Оценочные средства тоже пересобираются: старые записи примерных
        # могли хранить перечень одной ячейкой — делим и чистим при переносе.
        assessment_rows: list[AssessmentRowWrite] = []
        seen_items: set[tuple[str, str, str]] = set()
        for row in data.assessment_rows:
            for item in split_assessment_items(row.text):
                key = (row.section, row.column, item.lower())
                if key in seen_items:
                    continue
                seen_items.add(key)
                assessment_rows.append(
                    AssessmentRowWrite(section=row.section, column=row.column, text=item)
                )
        await self._replace_assessment_rows(work_program, assessment_rows)
        await self._replace_sample_editions(work_program, data.editions)
        work_program.sample_program_id = sample.id
        await self._clear_generated_files(work_program)
        await self._session.commit()
        return await self.get(work_program.id, user)

    async def _replace_sample_competency_rows(
        self, work_program: WorkProgram, data: SampleContentData
    ) -> None:
        """Умения и знания: коды компетенций сверяются с дисциплиной РП.

        Сами коды не создаются — тексты привязываются к компетенциям,
        которые уже есть у дисциплины; незнакомые коды пропускаются.
        Тексты чистятся по краям (скобки, знаки препинания): строки должны
        начинаться и заканчиваться буквой, иначе деталь РП не отдаётся.
        Не проходящие очистку формулировки пропускаются.
        """
        competencies = await self._competencies.list_for_discipline(work_program.discipline_id)
        by_code = {_normalized_code(item.index): item for item in competencies}
        rows: list[WorkProgramCompetencyRow] = []
        for group in data.competencies:
            competency = by_code.get(_normalized_code(group.code))
            if competency is None:
                continue
            for kind, texts in (("skill", group.skills), ("knowledge", group.knowledge)):
                for text in texts:
                    cleaned = text.strip(_COMPETENCY_EDGE_CHARS)
                    if not cleaned or not has_letter_edges(cleaned):
                        continue
                    rows.append(
                        WorkProgramCompetencyRow(
                            competency_id=competency.id,
                            kind=kind,
                            text=cleaned,
                            position=len(rows),
                        )
                    )
        work_program.competency_rows.clear()
        await self._session.flush()
        for position, row in enumerate(rows):
            row.position = position
            work_program.competency_rows.append(row)
        await self._session.flush()

    async def _replace_sample_editions(
        self, work_program: WorkProgram, editions: list[Any]
    ) -> None:
        """Издания примерной программы: ищем их в справочнике или создаём."""
        publication_ids: list[uuid.UUID] = []
        seen: set[uuid.UUID] = set()
        for edition in editions:
            publication = await self._find_or_create_publication(edition, work_program)
            if publication.id not in seen:
                seen.add(publication.id)
                publication_ids.append(publication.id)
        work_program.editions.clear()
        await self._session.flush()
        for position, publication_id in enumerate(publication_ids):
            work_program.editions.append(
                WorkProgramEdition(
                    publication_id=publication_id,
                    position=position,
                    # Дату обращения пользователь проставит сам.
                    access_date=None,
                    category=EDITION_CATEGORY_MAIN,
                )
            )
        await self._session.flush()

    async def _find_or_create_publication(self, edition: Any, work_program: WorkProgram) -> Any:
        existing = await self._publications.find_similar(
            title=edition.title,
            authors=edition.authors or "",
            year=edition.year,
        )
        if existing is not None:
            return existing
        publication = Publication(
            kind=edition.kind,
            title=edition.title,
            authors=edition.authors or "",
            title_info=edition.title_info or "",
            place=edition.place or "",
            publisher=edition.publisher or "",
            year=edition.year,
            pages=edition.pages or "",
            url=edition.url or "",
            created_by_id=work_program.created_by_id,
        )
        await self._publications.add(publication)
        return publication

    # ------------------------------------------------------------------ генерация

    async def generate(self, work_program_id: uuid.UUID, user: User) -> WorkProgram:
        work_program = await self._load(work_program_id, user, write=True)
        if work_program.current_step < MAX_STEP:
            raise ValidationError("Сначала пройдите все этапы редактирования")
        errors = await self._validate(work_program, for_generation=True)
        if errors:
            raise ValidationError(errors[0].message)

        plan, discipline, context = await self._build_context(work_program)
        docx_content = self._renderer.render(context)
        group_name = work_program.group_name or plan.group_name
        base_name = _file_base_name(group_name, discipline.name)
        docx_name = f"{base_name}.docx"
        pdf_name = f"{base_name}.pdf"
        prepared = await self._converter.prepare(docx_content, file_name=docx_name)
        docx_file = await self._files.save(prepared.docx, docx_name, DOCX_CONTENT_TYPE)
        try:
            pdf_file = await self._files.save(prepared.pdf, pdf_name, PDF_CONTENT_TYPE)
        except Exception:
            await self._files.discard(docx_file)
            await self._session.rollback()
            raise

        work_program.docx_file_id = docx_file.id
        work_program.pdf_file_id = pdf_file.id
        work_program.is_completed = True
        try:
            await self._session.commit()
        except Exception:
            await self._files.discard(docx_file)
            await self._files.discard(pdf_file)
            await self._session.rollback()
            raise
        return await self.get(work_program.id, user)

    async def _material_support_lines(self, work_program: WorkProgram) -> list[str]:
        """Строки МТО: группа аудиторий и перечисление выбранных аудиторий.

        Каждая группа — отдельная строка (в DOCX это отдельный абзац),
        аудитории внутри группы перечисляются в одной строке.
        """
        selected_ids = {str(item) for item in work_program.auditorium_ids}
        if not selected_ids:
            return []
        auditoriums = await self._auditoriums.list_by_owner(work_program.plan_id, 0, 1000)
        groups = await self._auditorium_groups.list_by_owner(work_program.plan_id, 0, 1000)
        selected = [item for item in auditoriums if str(item.id) in selected_ids]
        if not selected:
            return []

        grouped: dict[uuid.UUID | None, list[Auditorium]] = defaultdict(list)
        for auditorium in selected:
            grouped[auditorium.group_id].append(auditorium)

        lines: list[str] = []
        for group in groups:
            items = grouped.get(group.id)
            if not items:
                continue
            names = ", ".join(f'"{auditorium.name}"' for auditorium in items)
            lines.append(f"{group.name}: {names}" if group.name else names)
        ungrouped = grouped.get(None)
        if ungrouped:
            names = ", ".join(f'"{auditorium.name}"' for auditorium in ungrouped)
            lines.append(names)
        return lines

    async def _build_context(
        self, work_program: WorkProgram
    ) -> tuple[EducationalPlan, Discipline, dict[str, object]]:
        plan = work_program.plan
        discipline = work_program.discipline
        competencies = await self._competencies.list_for_discipline(discipline.id)
        specialty = await self._specialties.get_by_code(plan.spec_code)
        department = None
        if specialty is not None and specialty.department_id is not None:
            department = await self._departments.get_by_id(specialty.department_id)
        college_profile = await self._college_profile.get_singleton()
        responsible_snapshot = self._stored_responsible(work_program)

        def _snapshot(label: str, fallback: str | None) -> str | None:
            """Подставить сохранённый текст подписи, иначе значение из справочника."""
            return responsible_snapshot.get(label, fallback)

        positions: dict[str, dict[str, object]] = {}
        for code in _POSITION_CODES:
            position = await self._positions.get_by_code(code)
            holder = None
            if position is not None:
                holders = await self._users.list_by_position_id(position.id)
                holder = holders[0] if holders else None
            positions[code] = {
                "name": position.name if position else None,
                # В документ ФИО поступает в формате «И.О. Фамилия».
                "full_name": _snapshot(
                    _POSITION_RESPONSIBLE_LABELS[code],
                    holder.doc_name if holder else None,
                ),
            }

        author = work_program.created_by
        controls = await self._controls.list_by_owner(work_program.discipline_id, 0, 100)
        hours = await self._read_hours(work_program, controls)
        rows_by_competency: dict[uuid.UUID, dict[str, list[dict[str, object]]]] = defaultdict(
            lambda: {"skill": [], "knowledge": []}
        )
        for row in work_program.competency_rows:
            rows_by_competency[row.competency_id][row.kind].append(
                {"text": row.text, "position": row.position}
            )

        competency_context: list[dict[str, object]] = []
        competency_skills: list[str] = []
        competency_knowledge: list[str] = []
        for item in competencies:
            grouped = rows_by_competency[item.id]
            for skill in grouped["skill"]:
                text = skill.get("text")
                if isinstance(text, str) and text.strip():
                    competency_skills.append(text.strip())
            for knowledge in grouped["knowledge"]:
                text = knowledge.get("text")
                if isinstance(text, str) and text.strip():
                    competency_knowledge.append(text.strip())
            competency_context.append(
                {
                    "index": item.index,
                    "code": item.code,
                    "name": normalize_competency_name(item.name),
                    "skills": grouped["skill"],
                    "knowledge": grouped["knowledge"],
                }
            )
        theme_competency_codes = ", ".join(item.index for item in competencies)
        competencies_codes = "\n".join(item.index for item in competencies)
        # Каждый пункт умений/знаний — с новой строки (в шаблоне выравнивание по ширине).
        competencies_skills = "\n".join(competency_skills)
        competencies_knowledge = "\n".join(competency_knowledge)
        additional_editions = await self._edition_lines(work_program, EDITION_CATEGORY_ADDITIONAL)

        assessment: dict[str, dict[str, list[dict[str, object]]]] = {
            section: {column: [] for column in ("result", "criteria", "method")}
            for section in (ASSESSMENT_SECTION_SKILLS, ASSESSMENT_SECTION_KNOWLEDGE)
        }
        for assessment_row in work_program.assessment_rows:
            assessment[assessment_row.section][assessment_row.column].append(
                {"text": assessment_row.text, "position": assessment_row.position}
            )

        def _format_assessment_items(items: list[dict[str, object]]) -> str:
            formatted: list[str] = []
            for item in items:
                raw = str(item.get("text") or "").strip()
                if not raw:
                    continue
                text = raw
                # нормализуем маркеры/окончания, затем приводим к формату "- ...;"
                while text.startswith(("-", "•", "*")):
                    text = text[1:].strip()
                text = text.rstrip(";").rstrip(".").strip()
                if not text:
                    continue
                formatted.append(f"- {text};")
            return "\n".join(formatted)

        def merged_assessment(section: str) -> list[dict[str, str]]:
            """Одна строка на категорию: все пункты в одной ячейке (формат '- ...;')."""
            columns = assessment[section]
            has_any = any(columns[column] for column in ("result", "criteria", "method"))
            if not has_any:
                return []
            return [
                {
                    column: _format_assessment_items(columns[column])
                    for column in ("result", "criteria", "method")
                }
            ]

        cmk = author.cmk if author is not None else None
        # Протокол и приказ ФГОС пользователь не редактирует: в документ
        # попадают актуальные значения учебного плана.
        ratif_number = plan.ratif_number
        ratif_date = plan.ratif_date
        fgos_number = plan.fgos_number
        fgos_date = plan.fgos_date
        context: dict[str, object] = {
            "plan": {
                "file_name": plan.file_name,
                "group_name": work_program.group_name or plan.group_name,
                "spec_code": plan.spec_code,
                "spec_name": plan.spec_name,
                "fgos_version": plan.fgos_version,
                "document_type": plan.document_type,
                "ed_form": plan.ed_form,
                "year_begin": plan.year_begin,
                "fgos_number": fgos_number,
                "fgos_date": fgos_date,
                "ratif_number": ratif_number,
                "ratif_date": ratif_date,
                "ratif_name": plan.ratif_name,
                **_plan_kind_context(plan.document_type, plan.program_kind),
            },
            "discipline": {
                "index": discipline.index,
                "name": discipline.name,
                **_discipline_part_context(discipline),
            },
            "college": {
                "ministry_name": college_profile.ministry_name if college_profile else None,
                "organization_name": (
                    college_profile.organization_name if college_profile else None
                ),
                "organization_short_name": (
                    college_profile.organization_short_name if college_profile else None
                ),
            },
            "department": {
                "code": department.code if department else None,
                "name": department.name if department else None,
                "head": {
                    "full_name": _snapshot(
                        RESPONSIBLE_DEPARTMENT_HEAD,
                        (
                            department.head.doc_name
                            if department is not None and department.head is not None
                            else None
                        ),
                    )
                },
            },
            "user": {
                # Составитель не редактируется вручную — всегда актуальное ФИО
                # в формате рабочей программы «И.О. Фамилия».
                "full_name": author.doc_name if author is not None else None,
                "cmk": {
                    "code": cmk.code if cmk else None,
                    "name": cmk.name if cmk else None,
                    "chair": {
                        "full_name": _snapshot(
                            RESPONSIBLE_CMK_CHAIR,
                            cmk.chair.doc_name if cmk and cmk.chair else None,
                        )
                    },
                },
            },
            "positions": positions,
            "competencies": competency_context,
            "competencies_codes": competencies_codes,
            "competencies_skills": competencies_skills,
            "competencies_knowledge": competencies_knowledge,
            "hours": {
                "total_max": hours.total_max,
                "practice_total": hours.practice_total,
                "attestation_type": hours.attestation_type,
                "rows": _hours_context_rows(hours),
                "practical_components": hours.practical_components,
            },
            "themes": self._docx_theme_rows(work_program, hours, theme_competency_codes),
            "material_support": await self._material_support_lines(work_program),
            "editions": await self._edition_lines(work_program, EDITION_CATEGORY_MAIN),
            "additional_editions": additional_editions,
            # Флаг для шаблона: глава «Дополнительные источники» только при наличии.
            "has_additional_editions": bool(additional_editions),
            "assessment": assessment,
            "assessment_skills_rows": merged_assessment(ASSESSMENT_SECTION_SKILLS),
            "assessment_knowledge_rows": merged_assessment(ASSESSMENT_SECTION_KNOWLEDGE),
            "work_program": {
                "group_name": work_program.group_name,
                "year_begin": work_program.year_begin,
                "current_step": work_program.current_step,
                "is_completed": work_program.is_completed,
            },
            "meta": {"generated_at": datetime.now()},
        }
        return plan, discipline, context

    # ------------------------------------------------------------------ ответы

    async def _editions_read(self, work_program: WorkProgram) -> list[EditionRead]:
        """Прикреплённые источники с готовой строкой ссылки для ответа API."""
        publications = await self._publications.list_by_ids(
            [row.publication_id for row in work_program.editions]
        )
        by_id = {publication.id: publication for publication in publications}
        lines: list[EditionRead] = []
        for row in work_program.editions:
            publication = by_id.get(row.publication_id)
            if publication is None:
                continue
            lines.append(
                EditionRead(
                    publication_id=row.publication_id,
                    access_date=row.access_date,
                    category=row.category,
                    kind=publication.kind,
                    title=publication.title,
                    reference=build_reference(publication),
                )
            )
        return lines

    def to_read(self, work_program: WorkProgram) -> WorkProgramRead:
        return WorkProgramRead(
            id=work_program.id,
            plan_id=work_program.plan_id,
            discipline_id=work_program.discipline_id,
            created_by_id=work_program.created_by_id,
            created_by_name=(
                work_program.created_by.short_name if work_program.created_by else None
            ),
            year_begin=work_program.year_begin,
            group_name=work_program.group_name,
            spec_code=work_program.plan.spec_code,
            spec_name=work_program.plan.spec_name,
            discipline_index=work_program.discipline.index,
            discipline_name=work_program.discipline.name,
            current_step=work_program.current_step,
            is_completed=work_program.is_completed,
            verified=work_program.verified,
            created_at=work_program.created_at,
            updated_at=work_program.updated_at,
            has_docx=work_program.docx_file_id is not None,
            has_pdf=work_program.pdf_file_id is not None,
            docx_file_name=(
                work_program.docx_file.original_name if work_program.docx_file else None
            ),
            pdf_file_name=(work_program.pdf_file.original_name if work_program.pdf_file else None),
            discipline_semester_numbers=sorted(
                {s.number for s in (work_program.discipline.semesters or [])}
            ),
        )

    def _sections_read(self, work_program: WorkProgram) -> list[SectionRead]:
        theme_numbers, entry_labels = _numbering(work_program)
        result: list[SectionRead] = []
        for section_index, section in enumerate(_ordered_sections(work_program), start=1):
            aggregate = _section_hours(section)
            themes: list[ThemeRead] = []
            for theme in _ordered_themes(section):
                themes.append(
                    ThemeRead(
                        id=theme.id,
                        title=theme.title,
                        content=theme.content,
                        total_hours=theme.total_hours,
                        competency_codes=list(theme.competency_codes or []),
                        number=theme_numbers.get(theme.id, ""),
                        position=theme.position,
                        effective_hours=_theme_hours(theme),
                        entries=[
                            ThemeEntryRead(
                                id=entry.id,
                                kind=entry.kind,
                                title=entry.title,
                                hours=entry.hours,
                                label=entry_labels.get(entry.id, ""),
                                position=entry.position,
                            )
                            for entry in _ordered_entries(theme)
                        ],
                    )
                )
            result.append(
                SectionRead(
                    id=section.id,
                    semester=section.semester,
                    title=section.title,
                    number=section_index,
                    position=section.position,
                    total_hours=int(aggregate["total"]),
                    practical_hours=int(aggregate["practical"]),
                    self_study_hours=int(aggregate["self_study"]),
                    has_practical_lab=bool(aggregate["has_practical_lab"]),
                    themes=themes,
                )
            )
        return result

    def _docx_theme_rows(
        self, work_program: WorkProgram, hours: HoursRead, competency_codes: str
    ) -> list[dict[str, object]]:
        """Строки тематического плана с объединением ячеек как в редакторе.

        Ключи `merge_columns`, `vmerge` и `bold_cells` обрабатывает рендерер:
        строки разделов и итогов объединяют первые два столбца, строки темы
        вертикально объединяют столбцы названия и кодов компетенций.
        """
        theme_numbers, entry_labels = _numbering(work_program)
        rows: list[dict[str, object]] = []
        for section_index, section in enumerate(_ordered_sections(work_program), start=1):
            aggregate = _section_hours(section)
            title = section.title.strip()
            rows.append(
                {
                    "name": f"Раздел {section_index}. {title}".strip(),
                    "content": "",
                    "total_hours": aggregate["total"],
                    "competencies": "",
                    "merge_columns": 2,
                    "bold_cells": [0, 1],
                }
            )
            for theme in _ordered_themes(section):
                entries = _ordered_entries(theme)
                lectures = [entry for entry in entries if entry.kind == THEME_ENTRY_LECTURE]
                practicals = [
                    entry
                    for entry in entries
                    if entry.kind in (THEME_ENTRY_PRACTICE, THEME_ENTRY_LAB)
                ]
                self_studies = [entry for entry in entries if entry.kind == THEME_ENTRY_SELF_STUDY]
                theme_codes = ", ".join(sorted(theme.competency_codes or [])) or competency_codes
                # Первая строка темы: «Тема N.M», «Содержание» и коды компетенций.
                rows.append(
                    {
                        "name": f"Тема {theme_numbers.get(theme.id, '')} {theme.title}".strip(),
                        "content": "Содержание",
                        "total_hours": _theme_hours(theme),
                        "competencies": theme_codes,
                        "vmerge": "restart",
                        "bold_cells": [1, 2],
                    }
                )
                for entry in lectures:
                    rows.append(_docx_entry_row(entry, entry_labels))
                if practicals:
                    rows.append(
                        {
                            "name": "",
                            "content": "В том числе практических занятий и лабораторных работ",
                            "total_hours": sum(int(entry.hours or 0) for entry in practicals),
                            "competencies": "",
                            "vmerge": "continue",
                            "bold_cells": [1, 2],
                        }
                    )
                    for entry in practicals:
                        rows.append(_docx_entry_row(entry, entry_labels))
                if self_studies:
                    rows.append(
                        {
                            "name": "",
                            "content": "Самостоятельные работы",
                            "total_hours": sum(int(entry.hours or 0) for entry in self_studies),
                            "competencies": "",
                            "vmerge": "continue",
                            "bold_cells": [1, 2],
                        }
                    )
                    for entry in self_studies:
                        rows.append(_docx_entry_row(entry, entry_labels))
        for _, label, value in _remaining_hours(hours):
            rows.append(
                {
                    "name": label,
                    "content": "",
                    "total_hours": value,
                    "competencies": "",
                    "merge_columns": 2,
                    "bold_cells": [0, 1],
                }
            )
        themes_total, remaining_total = _thematic_totals(work_program, hours)
        rows.append(
            {
                "name": "Всего",
                "content": "",
                "total_hours": themes_total + remaining_total,
                "competencies": "",
                "merge_columns": 2,
                "bold_cells": [0, 1],
            }
        )
        return rows

    async def to_detail(
        self, work_program: WorkProgram, user: User | None = None
    ) -> WorkProgramDetail:
        # Тип аттестации из учебного плана нельзя менять в программе.
        controls = await self._controls.list_by_owner(work_program.discipline_id, 0, 100)
        hours = await self._read_hours(work_program, controls)
        hours.attestation_type_locked = _attestation_type_from_controls(controls) is not None
        semesters = sorted(work_program.discipline.semesters, key=lambda item: item.number)
        plan = await self._plans.get_by_id(work_program.plan_id)
        mandatory_diff_credits = bool(plan.mandatory_diff_credits) if plan is not None else True
        moves_by_semester = _diff_credit_moves_by_semester(
            work_program.discipline, controls, mandatory_diff_credits
        )
        competencies = await self._competencies.list_for_discipline(work_program.discipline_id)
        return WorkProgramDetail(
            **self.to_read(work_program).model_dump(),
            sample_program=(
                self.sample_read(work_program.sample_program)
                if work_program.sample_program
                else None
            ),
            hours=hours,
            competency_rows=[
                CompetencyRowRead(
                    id=row.id,
                    competency_id=row.competency_id,
                    kind=row.kind,
                    text=row.text,
                    position=row.position,
                )
                for row in work_program.competency_rows
            ],
            sections=self._sections_read(work_program),
            auditorium_ids=list(work_program.auditorium_ids),
            editions=await self._editions_read(work_program),
            assessment_rows=[
                AssessmentRowRead(
                    id=row.id,
                    section=row.section,
                    column=row.column,
                    text=row.text,
                    position=row.position,
                )
                for row in work_program.assessment_rows
            ],
            responsible=await self._responsible(work_program),
            competencies=[
                WorkProgramCompetencyRead(
                    id=item.id,
                    index=item.index,
                    code=item.code,
                    name=normalize_competency_name(item.name),
                )
                for item in competencies
            ],
            discipline_total_hours=int(work_program.discipline.total_hours or 0),
            discipline_semesters=[
                SemesterHoursRead(
                    number=semester.number,
                    total_hours=max(
                        0,
                        int(semester.total_hours or 0)
                        - sum(moves_by_semester.get(semester.id, {}).values()),
                    ),
                    theory_hours=max(
                        0,
                        int(semester.lecture_hours or 0)
                        - int(moves_by_semester.get(semester.id, {}).get("lecture_hours", 0)),
                    ),
                    practice_hours=max(
                        0,
                        int(semester.practice_hours or 0)
                        - int(moves_by_semester.get(semester.id, {}).get("practice_hours", 0)),
                    ),
                    lab_hours=max(
                        0,
                        int(semester.lab_hours or 0)
                        - int(moves_by_semester.get(semester.id, {}).get("lab_hours", 0)),
                    ),
                    self_study_hours=int(semester.self_study_hours or 0),
                    individual_project_hours=int(semester.project_hours or 0),
                )
                for semester in semesters
            ],
            validation_errors=await self._validate(work_program),
            generation_errors=await self._validate(work_program, for_generation=True),
            samples_processing=(
                await self._samples.has_processing_for_user(user.id) if user else False
            ),
        )

    @staticmethod
    def _format_protocol(number: str | None, date_value: datetime | None) -> str | None:
        parts: list[str] = []
        if number:
            parts.append(f"№ {number}")
        if date_value is not None:
            parts.append(f"от {date_value.strftime('%d.%m.%Y')}")
        return " ".join(parts) if parts else None

    async def _linked_responsible(self, work_program: WorkProgram) -> list[ResponsiblePersonRead]:
        """Актуальные значения ответственных лиц из связанных справочников."""
        result: list[ResponsiblePersonRead] = []
        author = work_program.created_by
        result.append(
            ResponsiblePersonRead(
                label=RESPONSIBLE_CREATOR,
                full_name=author.doc_name if author is not None else None,
                linked_full_name=author.doc_name if author is not None else None,
                editable=False,
            )
        )
        cmk = author.cmk if author is not None else None
        result.append(
            ResponsiblePersonRead(
                label=RESPONSIBLE_CMK_CHAIR,
                full_name=cmk.chair.doc_name if cmk and cmk.chair else None,
                linked_full_name=cmk.chair.doc_name if cmk and cmk.chair else None,
            )
        )
        protocol = self._format_protocol(
            work_program.plan.ratif_number, work_program.plan.ratif_date
        )
        result.append(
            ResponsiblePersonRead(
                label=RESPONSIBLE_PROTOCOL,
                full_name=protocol,
                linked_full_name=protocol,
                editable=False,
            )
        )
        order = self._format_protocol(work_program.plan.fgos_number, work_program.plan.fgos_date)
        result.append(
            ResponsiblePersonRead(
                label=RESPONSIBLE_FGOS_ORDER,
                full_name=order,
                linked_full_name=order,
                editable=False,
            )
        )
        specialty = await self._specialties.get_by_code(work_program.plan.spec_code)
        department = None
        if specialty is not None and specialty.department_id is not None:
            department = await self._departments.get_by_id(specialty.department_id)
        department_head = (
            department.head.doc_name
            if department is not None and department.head is not None
            else None
        )
        result.append(
            ResponsiblePersonRead(
                label=RESPONSIBLE_DEPARTMENT_HEAD,
                full_name=department_head,
                linked_full_name=department_head,
            )
        )
        for code in _POSITION_CODES:
            position = await self._positions.get_by_code(code)
            holder = None
            if position is not None:
                holders = await self._users.list_by_position_id(position.id)
                holder = holders[0] if holders else None
            full_name = holder.doc_name if holder else None
            result.append(
                ResponsiblePersonRead(
                    label=_POSITION_RESPONSIBLE_LABELS[code],
                    full_name=full_name,
                    linked_full_name=full_name,
                )
            )
        return result

    async def _responsible(self, work_program: WorkProgram) -> list[ResponsiblePersonRead]:
        """Сохранённый текст ответственных лиц с актуальной связанной ссылкой."""
        stored = self._stored_responsible(work_program)
        result: list[ResponsiblePersonRead] = []
        for person in await self._linked_responsible(work_program):
            # Создателя не редактируют и не обновляют кнопкой: показываем актуальное
            # значение справочника. Остальные строки берут сохранённый текст.
            if person.editable and person.label in stored:
                full_name = stored[person.label]
            else:
                full_name = person.full_name
            result.append(person.model_copy(update={"full_name": full_name}))
        return result

    @staticmethod
    def _stored_responsible(work_program: WorkProgram) -> dict[str, str | None]:
        """Разобрать сохранённый снимок ответственных лиц в словарь по подписи."""
        result: dict[str, str | None] = {}
        for item in work_program.responsible or []:
            if not isinstance(item, dict):
                continue
            label = item.get("label")
            if not isinstance(label, str) or not label.strip():
                continue
            value = item.get("full_name")
            if value is None:
                result[label.strip()] = None
            elif isinstance(value, str):
                result[label.strip()] = value.strip() or None
        return result

    async def _merge_responsible(
        self, work_program: WorkProgram, rows: list[ResponsiblePersonWrite]
    ) -> list[dict[str, str | None]]:
        """Сохранить присланные тексты, не теряя обязательные строки подписей."""
        linked = await self._linked_responsible(work_program)
        current = self._stored_responsible(work_program)
        incoming: dict[str, str | None] = {}
        for row in rows:
            label = row.label.strip()
            if not label or label in incoming:
                continue
            if all(person.label != label for person in linked):
                continue
            value = row.full_name.strip() if row.full_name is not None else None
            incoming[label] = value or None
        result: list[dict[str, str | None]] = []
        for person in linked:
            if not person.editable:
                # Создатель, протокол и приказ всегда берутся из справочника.
                value = person.full_name
            elif person.label in incoming:
                value = incoming[person.label]
            else:
                value = current.get(person.label, person.full_name)
            result.append({"label": person.label, "full_name": value})
        return result

    async def get_file(
        self, work_program_id: uuid.UUID, user: User, kind: Literal["docx", "pdf"]
    ) -> tuple[StoredFile, bytes]:
        work_program = await self._load(work_program_id, user)
        if not work_program.is_completed:
            raise ValidationError(
                "Скачать файл можно только после полного создания рабочей программы"
            )
        errors = await self._validate(work_program)
        if errors:
            raise ValidationError("Скачать файл можно только после исправления всех ошибок")
        file_id = work_program.docx_file_id if kind == "docx" else work_program.pdf_file_id
        if file_id is None:
            raise NotFoundError(f"Файл {kind} рабочей программы не найден")
        return await self._files.read(file_id)
