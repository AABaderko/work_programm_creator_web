"""Черновик, пошаговое сохранение и генерация рабочих программ."""

from __future__ import annotations

import re
import uuid
from collections import defaultdict
from datetime import datetime
from typing import Any, Literal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.competency_text import normalize_competency_name
from app.core.docx_renderer import DocxTemplateRenderer
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationError
from app.core.plan_constants import PROGRAM_KIND_PROFESSION, PROGRAM_KIND_SPECIALTY
from app.core.practical_components import (
    DEFAULT_PRACTICAL_COMPONENTS,
    HOUR_COMPONENT_CODES,
    HOUR_COMPONENT_LABELS,
)
from app.models.discipline import Discipline, DisciplineControl, DisciplineSemester
from app.models.educational_plan import EducationalPlan
from app.models.stored_file import StoredFile
from app.models.user import User
from app.models.work_program import (
    ASSESSMENT_SECTION_KNOWLEDGE,
    ASSESSMENT_SECTION_SKILLS,
    THEME_ENTRY_CONTENT,
    THEME_ENTRY_LAB,
    THEME_ENTRY_LECTURE,
    THEME_ENTRY_PRACTICE,
    THEME_ENTRY_SELF_STUDY,
    SampleProgram,
    WorkProgram,
    WorkProgramAssessmentRow,
    WorkProgramCompetencyRow,
    WorkProgramSection,
    WorkProgramTheme,
    WorkProgramThemeEntry,
)
from app.repositories.college_profile import CollegeProfileRepository
from app.repositories.competency import CompetencyRepository
from app.repositories.department import DepartmentRepository
from app.repositories.educational_plan import EducationalPlanRepository
from app.repositories.plan_base import PlanEntityRepository
from app.repositories.position import PositionRepository
from app.repositories.sample_program import SampleProgramRepository
from app.repositories.specialty_department import SpecialtyDepartmentRepository
from app.repositories.user import UserRepository
from app.repositories.work_program import WorkProgramRepository
from app.repositories.work_program_settings import WorkProgramSettingsRepository
from app.schemas.work_program import (
    MAX_STEP,
    AssessmentRowRead,
    AvailableDisciplineRead,
    CompetencyRowRead,
    HoursRead,
    HoursRowRead,
    HoursUpdate,
    ResponsiblePersonRead,
    SampleProgramRead,
    SectionRead,
    SemesterHoursRead,
    ThemeEntryRead,
    ThemeRead,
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


def _file_base_name(group_name: str | None, discipline_name: str) -> str:
    """Имя файла «РП <группа> <дисциплина>» без запрещённых в именах файлов символов."""
    parts = ["РП", group_name or "", discipline_name]
    base = " ".join(part for part in parts if part.strip())
    base = re.sub(r"[\\/:*?\"<>|\r\n\t]+", " ", base)
    return re.sub(r"\s+", " ", base).strip()[:180] or "РП"


def _hour_defaults(discipline: Discipline) -> dict[str, Any]:
    """Часы по умолчанию из учебного плана и правила практической подготовки."""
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


def _section_hours(section: WorkProgramSection) -> dict[str, int | bool]:
    themes = _ordered_themes(section)
    entries = [entry for theme in themes for entry in _ordered_entries(theme)]
    practical = sum(
        int(entry.hours or 0)
        for entry in entries
        if entry.kind in (THEME_ENTRY_PRACTICE, THEME_ENTRY_LAB)
    )
    self_study = sum(
        int(entry.hours or 0) for entry in entries if entry.kind == THEME_ENTRY_SELF_STUDY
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
    """Оставшиеся часы семестра: курсовое проектирование, консультации, аттестация."""
    by_key = {row.key: int(row.hours or 0) for row in hours.rows}
    result: list[tuple[str, str, int]] = []
    course_project = by_key.get("course_project", 0)
    if course_project > 0:
        label = _COURSE_PROJECT_LABELS.get(hours.attestation_type, "Курсовое проектирование")
        result.append(("course_project", label, course_project))
    consultations = by_key.get("consultations", 0)
    if consultations > 0:
        result.append(("consultations", "Консультации", consultations))
    attestation = by_key.get("attestation", 0)
    if attestation > 0:
        result.append(("attestation", "Промежуточная аттестация", attestation))
    return result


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
    if entry.kind in (THEME_ENTRY_LECTURE, THEME_ENTRY_SELF_STUDY):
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
            material_support=[],
            editions=[],
        )
        await self._work_programs.add(work_program)
        await self._session.commit()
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
        if payload.material_support is not None:
            work_program.material_support = list(payload.material_support)
        if payload.editions is not None:
            work_program.editions = list(payload.editions)
        if payload.assessment_rows is not None:
            await self._replace_assessment_rows(work_program, payload.assessment_rows)

        await self._clear_generated_files(work_program)

        await self._session.commit()
        return await self.get(work_program.id, user)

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
        work_program = await self._load(work_program_id, user, write=True)
        if step != work_program.current_step:
            raise ValidationError(f"Сейчас доступен этап {work_program.current_step}, а не {step}")
        errors = self._validate_step(work_program, step)
        if errors:
            raise ValidationError(errors[0].message)
        if step < MAX_STEP:
            work_program.current_step = step + 1
            await self._clear_generated_files(work_program)
            await self._session.commit()
        return await self.get(work_program.id, user)

    def _validate_step(self, work_program: WorkProgram, step: int) -> list[ValidationItemRead]:
        return [item for item in self._validate(work_program) if item.step == step]

    def _validate(
        self, work_program: WorkProgram, *, for_generation: bool = False
    ) -> list[ValidationItemRead]:
        errors: list[ValidationItemRead] = []
        hours = self._read_hours(work_program)
        discipline = work_program.discipline

        if not work_program.verified:
            errors.append(
                ValidationItemRead(
                    step=1, message="Подтвердите проверку данных дисциплины и ответственных лиц"
                )
            )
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
                        "Укажите вид промежуточной аттестации для курсового проекта: "
                        "проект или работа"
                    ),
                )
            )

        semester_limits = self._semester_limits(work_program)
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

        if not work_program.material_support:
            errors.append(
                ValidationItemRead(
                    step=6,
                    message="Добавьте требования к материально-техническому обеспечению",
                )
            )

        if not work_program.editions:
            errors.append(
                ValidationItemRead(
                    step=7,
                    message="Добавьте хотя бы одно печатное или электронное издание",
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

    def _semester_limits(self, work_program: WorkProgram) -> dict[int, int]:
        return {
            semester.number: int(semester.total_hours or 0)
            for semester in work_program.discipline.semesters
        }

    def _read_hours(self, work_program: WorkProgram) -> HoursRead:
        """Часы для UI: все виды работ, включая нулевые значения."""
        data = work_program.hours or {}
        discipline = work_program.discipline
        defaults = _hour_defaults(discipline)
        raw_rows = data.get("rows")
        stored: dict[str, int] = {}
        if isinstance(raw_rows, list):
            for row in raw_rows:
                if isinstance(row, dict) and str(row.get("key", "")):
                    stored[str(row.get("key"))] = int(row.get("hours", 0))
        if not stored:
            stored = {str(row["key"]): int(row["hours"]) for row in defaults["rows"]}
        rows: list[HoursRowRead] = []
        for key in HOUR_COMPONENT_CODES:
            if key == "mandatory":
                continue
            label = HOUR_COMPONENT_LABELS.get(key)
            if label is None:
                continue
            field = _DISCIPLINE_HOUR_FIELDS.get(key)
            fallback = getattr(discipline, field, 0) if field else 0
            hours = stored.get(key, int(fallback or 0))
            rows.append(HoursRowRead(key=key, label=label, hours=int(hours)))
        components = data.get("practical_components")
        practical_components = (
            [str(item) for item in components]
            if isinstance(components, list)
            else list(DEFAULT_PRACTICAL_COMPONENTS)
        )
        practice_total = sum(row.hours for row in rows if row.key in set(practical_components))
        attestation_type = data.get("attestation_type")
        return HoursRead(
            total_max=int(data.get("total_max", defaults["total_max"])),
            practice_total=practice_total,
            practical_components=practical_components,
            attestation_type=attestation_type if attestation_type in ("проект", "работа") else None,
            rows=rows,
        )

    # ------------------------------------------------------------------ примерные программы

    async def list_samples(
        self,
        *,
        discipline_code: str | None,
        discipline_name: str,
        search: str | None,
        skip: int,
        limit: int,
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
        work_program = await self._load(work_program_id, user)
        return await self.list_samples(
            discipline_code=work_program.discipline.index,
            discipline_name=work_program.discipline.name,
            search=search,
            skip=skip,
            limit=limit,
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
        work_program = await self._load(work_program_id, user, write=True)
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
                discipline_code=work_program.discipline.index,
                discipline_name=work_program.discipline.name,
                file_id=stored_file.id,
                preview_pdf_file_id=(preview_file.id if preview_file is not None else None),
                created_by_id=user.id,
            )
            await self._samples.add(sample)
            work_program.sample_program_id = sample.id
            await self._clear_generated_files(work_program)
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

    def sample_read(self, sample: SampleProgram) -> SampleProgramRead:
        return SampleProgramRead(
            id=sample.id,
            discipline_code=sample.discipline_code,
            discipline_name=sample.discipline_name,
            file_name=sample.file.original_name if sample.file else None,
            preview_file_name=(
                sample.preview_pdf_file.original_name if sample.preview_pdf_file else None
            ),
            has_preview_pdf=sample.preview_pdf_file_id is not None,
            created_by_name=sample.created_by.full_name if sample.created_by else None,
            created_at=sample.created_at,
        )

    # ------------------------------------------------------------------ генерация

    async def generate(self, work_program_id: uuid.UUID, user: User) -> WorkProgram:
        work_program = await self._load(work_program_id, user, write=True)
        if work_program.current_step < MAX_STEP:
            raise ValidationError("Сначала пройдите все этапы редактирования")
        errors = self._validate(work_program, for_generation=True)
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

        positions: dict[str, dict[str, object]] = {}
        for code in _POSITION_CODES:
            position = await self._positions.get_by_code(code)
            holder = None
            if position is not None:
                holders = await self._users.list_by_position_id(position.id)
                holder = holders[0] if holders else None
            positions[code] = {
                "name": position.name if position else None,
                "full_name": holder.full_name if holder else None,
            }

        author = work_program.created_by
        hours = self._read_hours(work_program)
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
                if isinstance(text, str):
                    competency_skills.append(text)
            for knowledge in grouped["knowledge"]:
                text = knowledge.get("text")
                if isinstance(text, str):
                    competency_knowledge.append(text)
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
        competencies_skills = "; ".join(competency_skills)
        competencies_knowledge = "; ".join(competency_knowledge)

        assessment: dict[str, dict[str, list[dict[str, object]]]] = {
            section: {column: [] for column in ("result", "criteria", "method")}
            for section in (ASSESSMENT_SECTION_SKILLS, ASSESSMENT_SECTION_KNOWLEDGE)
        }
        for assessment_row in work_program.assessment_rows:
            assessment[assessment_row.section][assessment_row.column].append(
                {"text": assessment_row.text, "position": assessment_row.position}
            )

        def merged_assessment(section: str) -> list[dict[str, str]]:
            columns = assessment[section]
            length = max((len(items) for items in columns.values()), default=0)
            merged: list[dict[str, str]] = []
            for row_index in range(length):
                merged.append(
                    {
                        column: (
                            str(columns[column][row_index]["text"])
                            if row_index < len(columns[column])
                            else ""
                        )
                        for column in ("result", "criteria", "method")
                    }
                )
            return merged

        cmk = author.cmk if author is not None else None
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
                "fgos_number": plan.fgos_number,
                "fgos_date": plan.fgos_date,
                "ratif_number": plan.ratif_number,
                "ratif_date": plan.ratif_date,
                **_plan_kind_context(plan.document_type, plan.program_kind),
            },
            "discipline": {"index": discipline.index, "name": discipline.name},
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
                    "full_name": (
                        department.head.full_name
                        if department is not None and department.head is not None
                        else None
                    )
                },
            },
            "user": {
                "full_name": author.full_name if author is not None else None,
                "cmk": {
                    "code": cmk.code if cmk else None,
                    "name": cmk.name if cmk else None,
                    "chair": {"full_name": cmk.chair.full_name if cmk and cmk.chair else None},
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
                "rows": [
                    row.model_dump()
                    for row in sorted(hours.rows, key=lambda item: _hour_row_rank(item.key))
                    if row.hours > 0
                ],
                "practical_components": hours.practical_components,
            },
            "themes": self._docx_theme_rows(work_program, hours, theme_competency_codes),
            "material_support": list(work_program.material_support),
            "editions": list(work_program.editions),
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

    def to_read(self, work_program: WorkProgram) -> WorkProgramRead:
        return WorkProgramRead(
            id=work_program.id,
            plan_id=work_program.plan_id,
            discipline_id=work_program.discipline_id,
            created_by_id=work_program.created_by_id,
            created_by_name=(
                work_program.created_by.full_name if work_program.created_by else None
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

    async def to_detail(self, work_program: WorkProgram) -> WorkProgramDetail:
        hours = self._read_hours(work_program)
        # Тип аттестации из учебного плана нельзя менять в программе.
        controls = await self._controls.list_by_owner(work_program.discipline_id, 0, 100)
        hours.attestation_type_locked = _attestation_type_from_controls(controls) is not None
        semesters = sorted(work_program.discipline.semesters, key=lambda item: item.number)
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
            material_support=list(work_program.material_support),
            editions=list(work_program.editions),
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
                    total_hours=int(semester.total_hours or 0),
                    theory_hours=int(semester.lecture_hours or 0),
                    practice_hours=int(semester.practice_hours or 0),
                    lab_hours=int(semester.lab_hours or 0),
                    self_study_hours=int(semester.self_study_hours or 0),
                )
                for semester in semesters
            ],
            validation_errors=self._validate(work_program),
            generation_errors=self._validate(work_program, for_generation=True),
        )

    @staticmethod
    def _format_protocol(number: str | None, date_value: datetime | None) -> str | None:
        parts: list[str] = []
        if number:
            parts.append(f"№ {number}")
        if date_value is not None:
            parts.append(f"от {date_value.strftime('%d.%m.%Y')}")
        return " ".join(parts) if parts else None

    async def _responsible(self, work_program: WorkProgram) -> list[ResponsiblePersonRead]:
        result: list[ResponsiblePersonRead] = []
        if work_program.created_by is not None:
            result.append(
                ResponsiblePersonRead(
                    label="Составитель", full_name=work_program.created_by.full_name
                )
            )
        cmk = work_program.created_by.cmk if work_program.created_by else None
        result.append(
            ResponsiblePersonRead(
                label="Председатель ЦМК",
                full_name=cmk.chair.full_name if cmk and cmk.chair else None,
            )
        )
        result.append(
            ResponsiblePersonRead(
                label="Протокол ЦМК",
                full_name=self._format_protocol(
                    work_program.plan.ratif_number, work_program.plan.ratif_date
                ),
            )
        )
        result.append(
            ResponsiblePersonRead(
                label="Приказ ФГОС",
                full_name=self._format_protocol(
                    work_program.plan.fgos_number, work_program.plan.fgos_date
                ),
            )
        )
        specialty = await self._specialties.get_by_code(work_program.plan.spec_code)
        department = None
        if specialty is not None and specialty.department_id is not None:
            department = await self._departments.get_by_id(specialty.department_id)
        result.append(
            ResponsiblePersonRead(
                label="Заведующий отделением",
                full_name=(
                    department.head.full_name
                    if department is not None and department.head is not None
                    else None
                ),
            )
        )
        for code, label in (
            ("deputy_ur", "Заместитель директора по УР"),
            ("head_umr", "Заведующий отделом по УМР"),
        ):
            position = await self._positions.get_by_code(code)
            holder = None
            if position is not None:
                holders = await self._users.list_by_position_id(position.id)
                holder = holders[0] if holders else None
            result.append(
                ResponsiblePersonRead(label=label, full_name=holder.full_name if holder else None)
            )
        return result

    async def get_file(
        self, work_program_id: uuid.UUID, user: User, kind: Literal["docx", "pdf"]
    ) -> tuple[StoredFile, bytes]:
        work_program = await self._load(work_program_id, user)
        if not work_program.is_completed:
            raise ValidationError(
                "Скачать файл можно только после полного создания рабочей программы"
            )
        errors = self._validate(work_program)
        if errors:
            raise ValidationError("Скачать файл можно только после исправления всех ошибок")
        file_id = work_program.docx_file_id if kind == "docx" else work_program.pdf_file_id
        if file_id is None:
            raise NotFoundError(f"Файл {kind} рабочей программы не найден")
        return await self._files.read(file_id)
