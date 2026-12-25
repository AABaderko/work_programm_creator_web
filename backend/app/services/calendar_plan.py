"""Сервис календарно-тематических планов (КТП)."""

from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any, ClassVar

from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.calendar_plan_defaults import DEFAULT_LESSON_KINDS, ENTRY_KIND_TO_LESSON_KIND
from app.core.document_templates import KTP_BASE_CODE
from app.core.docx_renderer import DocxTemplateRenderer
from app.core.plan_constants import (
    CONTROL_TYPES,
    DIFF_CREDIT_CONTROL_TYPE,
)
from app.models.calendar_plan import CalendarPlan, CalendarPlanLesson
from app.models.cmk import Cmk
from app.models.discipline import Discipline, DisciplineControl, DisciplineSemester
from app.models.stored_file import StoredFile
from app.models.user import User
from app.models.work_program import (
    WorkProgram,
    WorkProgramSection,
    WorkProgramTheme,
)
from app.repositories.calendar_plan import CalendarPlanRepository
from app.repositories.college_profile import CollegeProfileRepository
from app.repositories.document_template import DocumentTemplateRepository
from app.repositories.position import PositionRepository
from app.repositories.user import UserRepository
from app.schemas.calendar_plan import (
    CalendarPlanDetail,
    CalendarPlanList,
    CalendarPlanRead,
    CalendarPlanSettingsRead,
    CalendarPlanUpdate,
    GoalTemplate,
    HoursTableCell,
    HoursTableRow,
    LessonCreatePayload,
    LessonKindConfig,
    LessonMovePayload,
    LessonPartialUpdate,
    LessonRead,
    LessonSplitPayload,
    LessonWrite,
    SectionHoursStatus,
    ThemeHoursCell,
    ThemeHoursStatus,
)
from app.services.pdf_converter import PdfConverter
from app.services.stored_file import StoredFileService
from app.services.work_program import (
    _ordered_entries,
    _ordered_sections,
    _ordered_themes,
    _plan_kind_context,
)

CREDIT_CONTROL_TYPE: int = 2  # Зачет (CONTROL_TYPES в plan_constants).
EXAM_CONTROL_TYPE: int = 1  # Экзамен (CONTROL_TYPES в plan_constants).
OTHER_CONTROL_TYPE: int = 100  # «Другое» (CONTROL_TYPES в plan_constants).

# Системные виды занятия: назначаются по типу контроля РП, пользователем не выбираются.
ATTESTATION_KIND_CODES: tuple[str, ...] = ("diff_credit", "credit")

# Аттестация, отображаемая в КТП отдельными пунктами без часов: в часах КТП
# учитываются только зачет и дифференцированный зачет.
DISPLAY_ONLY_CONTROL_TYPES: tuple[int, ...] = (EXAM_CONTROL_TYPE, OTHER_CONTROL_TYPE)

# Виды курсового проектирования: автоматически добавляются в настройки,
# применяется один из них — по типу, указанному в рабочей программе.
COURSE_PROJECT_KIND_CODES: tuple[str, ...] = ("course_project", "course_work")
AUTO_ADD_KIND_CODES: tuple[str, ...] = (*ATTESTATION_KIND_CODES, *COURSE_PROJECT_KIND_CODES)

DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_CONTENT_TYPE = "application/pdf"

DEPUTY_UR_POSITION_CODE = "deputy_ur"

HOUR_SOURCE_RU = {
    "lecture_hours": "лекции",
    "practice_hours": "практические занятия",
    "lab_hours": "лабораторные занятия",
    "self_study_hours": "самостоятельная работа",
    "consultation_hours": "консультации",
    "course_project_hours": "курсовой проект",
    "individual_hours": "индивидуальные занятия",
    "seminar_hours": "семинары",
    "group_hours": "групповые занятия",
}


def _course_for_semester(semester: int) -> int:
    return (max(1, semester) + 1) // 2


def _normalize_goal_template(raw: Any) -> dict[str, Any] | None:
    """Шаблон цели: новая структура или None (старые строковые шаблоны не поддерживаются)."""
    if not isinstance(raw, dict):
        return None
    try:
        return GoalTemplate.model_validate(raw).model_dump()
    except ValidationError:
        return None


def _normalize_type(raw: Any, fallback_name: str) -> dict[str, Any] | None:
    """Тип занятия: название + свой шаблон цели (None — шаблона нет)."""
    if isinstance(raw, dict):
        name = str(raw.get("name", "")).strip()
        if not name:
            return None
        return {"name": name, "goal_template": _normalize_goal_template(raw.get("goal_template"))}
    if isinstance(raw, str) and raw.strip():
        return {"name": raw.strip(), "goal_template": None}
    if fallback_name:
        return {"name": fallback_name, "goal_template": None}
    return None


def _normalize_lesson_types(item: dict[str, Any]) -> list[dict[str, Any]]:
    """Типы вида занятия: минимум один; легаси lesson_type/goal_template -> первый тип."""
    raw_types = item.get("lesson_types")
    types: list[dict[str, Any]] = []
    seen: set[str] = set()
    legacy_name = str(item.get("lesson_type", "")).strip()
    fallback = legacy_name or "Основной тип"
    if isinstance(raw_types, list):
        for raw in raw_types:
            normalized = _normalize_type(raw, fallback if not types else "")
            if normalized is None or normalized["name"] in seen:
                continue
            seen.add(str(normalized["name"]))
            types.append(normalized)
    if not types:
        # Легаси: единственный тип из поля lesson_type; шаблон цели вида — ему.
        legacy_template = _normalize_goal_template(item.get("goal_template"))
        types = [{"name": fallback, "goal_template": legacy_template}]
    return types


def _normalize_lesson_kinds(kinds: list[dict[str, Any]]) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in kinds:
        code = str(item.get("code", "")).strip()
        name = str(item.get("name", "")).strip()
        if not code or not name or code in seen:
            continue
        seen.add(code)
        normalized.append(
            {
                "code": code,
                "name": name,
                "hour_sources": [
                    str(x).strip() for x in (item.get("hour_sources") or []) if str(x).strip()
                ],
                "numbered": bool(item.get("numbered", False)),
                "lesson_types": _normalize_lesson_types(item),
                "enabled": bool(item.get("enabled", True)),
            }
        )
    return normalized


def _default_kinds() -> list[dict[str, Any]]:
    return _normalize_lesson_kinds([dict(x) for x in DEFAULT_LESSON_KINDS])


class CalendarPlanService:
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
        self._repo = CalendarPlanRepository(session)
        self._templates = DocumentTemplateRepository(session)

    # ------------------------------------------------------------------ kinds

    async def _get_settings_kinds(self) -> list[dict[str, Any]]:
        """Виды занятий из настроек пользователя.

        Пользователь может свободно добавлять и удалять виды. Автоматически
        восстанавливаются системные виды: аттестация (не выбираются вручную,
        назначаются по типу контроля РП) и виды курсового проектирования
        (выбор определяется типом, указанным в РП).
        """
        settings = await self._repo.get_settings()
        if settings is None or not settings.lesson_kinds:
            return _default_kinds()
        normalized = _normalize_lesson_kinds(settings.lesson_kinds)
        existing = {k["code"] for k in normalized}
        for kind in _default_kinds():
            if kind["code"] in AUTO_ADD_KIND_CODES and kind["code"] not in existing:
                normalized.append(kind)
        return normalized

    def _kind_map(self, kinds: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        return {k["code"]: k for k in kinds if k.get("enabled", True)}

    async def _clear_generated_files(self, plan: CalendarPlan) -> None:
        """Удалить сгенерированные DOCX/PDF — после изменения содержимого КТП.

        Как в рабочей программе: файлы нужно сформировать заново, чтобы они
        соответствовали актуальным данным.
        """
        for file_id in (plan.docx_file_id, plan.pdf_file_id):
            if file_id is not None:
                await self._files.delete(file_id)
        plan.docx_file_id = None
        plan.pdf_file_id = None

    def _hours_text(self, kind_hours: dict[str, int]) -> str:
        """Строка «какие часы и сколько» по элементам темы/раздела РП."""
        totals: dict[str, int] = {}
        for entry_kind, hours in kind_hours.items():
            if entry_kind == "content" or not hours:
                continue
            label = self._ENTRY_KIND_LABELS.get(entry_kind, entry_kind)
            totals[label] = totals.get(label, 0) + int(hours)
        return " · ".join(f"{label} {hours} ч" for label, hours in totals.items())

    def _resolved_type_name(self, lesson: CalendarPlanLesson, kind: dict[str, Any] | None) -> str:
        """Тип занятия: сохранённый, если ещё есть в настройках вида, иначе первый."""
        if kind is None:
            # Вид неизвестен (например, отображаемая аттестация) — тип сохранён
            # на самом занятии и не может быть подменён настройками.
            return lesson.lesson_type
        types = (kind or {}).get("lesson_types") or []
        for item in types:
            if isinstance(item, dict) and str(item.get("name", "")) == lesson.lesson_type:
                return lesson.lesson_type
        return self._default_type_name(kind)

    def _type_config(
        self, kind: dict[str, Any] | None, type_name: str | None
    ) -> dict[str, Any] | None:
        """Конфигурация типа занятия: по названию, иначе первый тип вида."""
        types = (kind or {}).get("lesson_types") or []
        if not types:
            return None
        for item in types:
            if isinstance(item, dict) and str(item.get("name", "")) == (type_name or ""):
                return item
        return types[0] if isinstance(types[0], dict) else None

    def _default_type_name(self, kind: dict[str, Any] | None) -> str:
        """Название типа занятия по умолчанию (первый тип вида)."""
        first = self._type_config(kind, None)
        return str(first.get("name", "")) if first else ""

    def _compose_goal(
        self, kind: dict[str, Any] | None, type_name: str | None, goal_data: dict[str, Any] | None
    ) -> str:
        """Собрать текст цели из шаблона типа занятия и заполненных полей.

        Базовый текст задаётся шаблоном, пользователь заполняет только поля
        (`fill`) и выбирает варианты (`choice`). Абзацы разделяются переводом строки.
        """
        type_config = self._type_config(kind, type_name)
        template = (type_config or {}).get("goal_template")
        if not isinstance(template, dict):
            return ""
        fills = (goal_data or {}).get("fills") or {}
        choices = (goal_data or {}).get("choices") or {}
        paragraphs: list[str] = []
        for segments in template.get("paragraphs") or []:
            parts: list[str] = []
            for segment in segments:
                seg_type = str(segment.get("type", ""))
                seg_id = str(segment.get("id", ""))
                if seg_type == "text":
                    parts.append(str(segment.get("text", "")))
                elif seg_type == "fill":
                    parts.append(str(fills.get(seg_id, "")).strip())
                elif seg_type == "choice":
                    options = [str(o) for o in (segment.get("options") or [])]
                    chosen = str(choices.get(seg_id, "")).strip()
                    parts.append(chosen if chosen in options else (options[0] if options else ""))
            paragraph = " ".join(" ".join(parts).split())
            if paragraph:
                paragraphs.append(paragraph)
        return "\n".join(paragraphs)

    def _goal_text(self, lesson: CalendarPlanLesson, kind: dict[str, Any] | None) -> str:
        """Итоговый текст цели занятия: из шаблона выбранного типа или пусто."""
        template = self._type_config(kind, lesson.lesson_type)
        if template and isinstance(template.get("goal_template"), dict):
            return self._compose_goal(kind, lesson.lesson_type, lesson.goal_data)
        return ""

    def _kind_display_name(self, lesson: CalendarPlanLesson, kind: dict[str, Any] | None) -> str:
        """Название вида занятия для документа: с номером при автонумерации.

        Нумерация относится к виду занятия («Практическая работа №1»),
        а не к теме занятия.
        """
        if kind is None:
            return lesson.lesson_kind
        name = str(kind.get("name", lesson.lesson_kind))
        if kind.get("numbered") and lesson.work_number is not None:
            return f"{name} №{lesson.work_number}"
        return name

    # -------------------------------------------------------------- work program

    async def _get_work_program(self, work_program_id: uuid.UUID) -> WorkProgram:
        result = await self._session.execute(
            select(WorkProgram)
            .where(WorkProgram.id == work_program_id)
            .options(
                selectinload(WorkProgram.discipline).selectinload(Discipline.semesters),
                selectinload(WorkProgram.plan),
                selectinload(WorkProgram.sections)
                .selectinload(WorkProgramSection.themes)
                .selectinload(WorkProgramTheme.entries),
                selectinload(WorkProgram.created_by).selectinload(User.cmk).selectinload(Cmk.chair),
                selectinload(WorkProgram.docx_file),
            )
            .execution_options(populate_existing=True)
        )
        wp = result.scalar_one_or_none()
        if wp is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Рабочая программа не найдена",
            )
        return wp

    def _ensure_ready(self, wp: WorkProgram) -> None:
        if wp.docx_file_id is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="КТП можно создать только из готовой рабочей программы (сгенерирован DOCX)",
            )

    def _courses_for_work_program(self, wp: WorkProgram) -> dict[int, list[int]]:
        semesters = sorted({s.number for s in wp.discipline.semesters})
        if not semesters:
            semesters = sorted({sec.semester for sec in wp.sections})
        courses: dict[int, list[int]] = {}
        for sem in semesters:
            courses.setdefault(_course_for_semester(sem), []).append(sem)
        return courses

    # ---------------------------------------------------- актуальные данные РП

    async def _deputy_director_doc_name(self) -> str | None:
        """ФИО зам. директора по УР в формате «И.О. Фамилия» (как в РП)."""
        positions = PositionRepository(self._session)
        users = UserRepository(self._session)
        position = await positions.get_by_code(DEPUTY_UR_POSITION_CODE)
        if position is None:
            return None
        holders = await users.list_by_position_id(position.id)
        return holders[0].doc_name if holders else None

    def _rp_title_values(self, wp: WorkProgram) -> dict[str, str]:
        """Значения титульных полей, наследуемые от рабочей программы.

        Составитель — полное ФИО автора; подписи зам. директора и
        председателя ЦМК — `doc_name` («И.О. Фамилия»), как в документах РП.
        """
        author = wp.created_by
        cmk_chair = author.cmk.chair if author is not None and author.cmk else None
        plan = wp.plan
        return {
            "teacher_name": author.full_name if author is not None else "",
            "cmk_chair_name": cmk_chair.doc_name if cmk_chair is not None else "",
            "specialty_code": plan.spec_code if plan is not None else "",
            "specialty_name": plan.spec_name if plan is not None else "",
            "discipline_code": wp.discipline.index or "",
            "discipline_name": wp.discipline.name or "",
            "specialty_title": (f"{plan.spec_code} {plan.spec_name}" if plan is not None else ""),
        }

    # ----------------------------------------------------------------- lessons

    def _build_lessons_for_course(
        self, wp: WorkProgram, course_semesters: list[int], kinds: list[dict[str, Any]]
    ) -> list[CalendarPlanLesson]:
        kind_map = self._kind_map(kinds)
        lessons: list[CalendarPlanLesson] = []
        position = 0
        for section in _ordered_sections(wp):
            if section.semester not in course_semesters:
                continue
            for theme in _ordered_themes(section):
                for entry in _ordered_entries(theme):
                    if entry.kind == "content" or entry.hours <= 0:
                        continue
                    kind = self._kind_for_entry(entry.kind, kind_map)
                    kind_code = str(kind["code"]) if kind else entry.kind
                    lesson_type = self._default_type_name(kind)
                    topic = (entry.title or theme.title or "").strip()
                    lessons.append(
                        CalendarPlanLesson(
                            position=position,
                            lesson_number=position + 1,
                            theme_title=topic,
                            hours=entry.hours,
                            lesson_type=lesson_type,
                            lesson_kind=kind_code,
                            goal=None,
                            goal_data=None,
                            homework=None,
                            source_theme_id=theme.id,
                            source_entry_id=entry.id,
                            semester=section.semester,
                            work_number=None,
                        )
                    )
                    position += 1
        # Часы курсового проектирования: занятие на семестр с часами КП
        # (после тем; пользователь может делить и править его как обычное).
        course_project_kind = self._course_project_kind_code(wp)
        course_project_type = self._default_type_name(kind_map.get(course_project_kind))
        for semester_number in course_semesters:
            semester_data = next(
                (s for s in wp.discipline.semesters if s.number == semester_number), None
            )
            hours = int((semester_data.course_project_hours if semester_data else 0) or 0)
            if hours <= 0:
                continue
            lessons.append(
                CalendarPlanLesson(
                    position=position,
                    lesson_number=position + 1,
                    theme_title="Курсовое проектирование",
                    hours=hours,
                    lesson_kind=course_project_kind,
                    lesson_type=course_project_type,
                    goal=None,
                    goal_data=None,
                    homework=None,
                    source_theme_id=None,
                    source_entry_id=None,
                    semester=semester_number,
                    work_number=None,
                )
            )
            position += 1
        self._recompute_numbers(lessons, kind_map)
        return lessons

    def _reorder_course_lessons(
        self,
        lessons: list[CalendarPlanLesson],
        semesters: list[int],
        kind_map: dict[str, dict[str, Any]],
    ) -> None:
        """Порядок занятий: темы по семестрам, затем курсовое проектирование,
        затем аттестация своего семестра."""
        ordered = sorted(lessons, key=lambda x: x.position)
        result: list[CalendarPlanLesson] = []
        for sem in semesters:
            result.extend(
                lesson
                for lesson in ordered
                if not lesson.is_locked
                and lesson.semester == sem
                and lesson.source_theme_id is not None
            )
            result.extend(
                lesson
                for lesson in ordered
                if not lesson.is_locked
                and lesson.semester == sem
                and lesson.source_theme_id is None
            )
            result.extend(
                lesson for lesson in ordered if lesson.is_locked and lesson.semester == sem
            )
        result.extend(lesson for lesson in ordered if lesson.semester not in semesters)
        self._reassign_positions(result)
        self._recompute_numbers(result, kind_map)

    def _kind_for_entry(
        self, entry_kind: str, kind_map: dict[str, dict[str, Any]]
    ) -> dict[str, Any] | None:
        code = ENTRY_KIND_TO_LESSON_KIND.get(entry_kind)
        if code is None:
            code = entry_kind
        return kind_map.get(code)

    def _recompute_numbers(
        self, lessons: list[CalendarPlanLesson], kind_map: dict[str, dict[str, Any]]
    ) -> None:
        work_counters: dict[str, int] = {}
        for idx, lesson in enumerate(lessons, start=1):
            lesson.lesson_number = idx
            kind = kind_map.get(lesson.lesson_kind)
            if kind and kind.get("numbered"):
                counter = work_counters.get(lesson.lesson_kind, 0) + 1
                work_counters[lesson.lesson_kind] = counter
                lesson.work_number = counter
            else:
                lesson.work_number = None

    # -------------------------------------------------------------------- CRUD

    async def list_plans(
        self,
        *,
        work_program_id: uuid.UUID | None = None,
        only_own: bool = False,
        user_id: uuid.UUID | None = None,
        skip: int = 0,
        limit: int = 200,
    ) -> CalendarPlanList:
        plans = await self._repo.list_all(
            work_program_id=work_program_id,
            only_own=only_own,
            user_id=user_id,
            skip=skip,
            limit=limit,
        )
        total = await self._repo.count(
            work_program_id=work_program_id, only_own=only_own, user_id=user_id
        )
        items = [self.to_read(plan) for plan in plans]
        return CalendarPlanList(items=items, total=total)

    async def create_from_work_program(
        self,
        *,
        work_program_id: uuid.UUID,
        course: int | None,
        user: User,
    ) -> list[CalendarPlanRead]:
        wp = await self._get_work_program(work_program_id)
        self._ensure_ready(wp)
        kinds = await self._get_settings_kinds()
        courses = self._courses_for_work_program(wp)
        if not courses:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Не удалось определить курсы по семестрам дисциплины",
            )

        target_courses = [course] if course is not None else sorted(courses.keys())
        created: list[CalendarPlan] = []
        rp = self._rp_title_values(wp)
        for course_num in target_courses:
            semesters = courses.get(course_num)
            if not semesters:
                continue
            existing = await self._repo.get_by_work_program_course(wp.id, course_num)
            if existing is not None:
                await self._refresh_title_from_work_program(existing)
                created.append(existing)
                continue
            plan = CalendarPlan(
                work_program_id=wp.id,
                course=course_num,
                semesters=semesters,
                discipline_code=rp["discipline_code"] or None,
                discipline_name=rp["discipline_name"],
                specialty_code=rp["specialty_code"] or None,
                specialty_name=rp["specialty_name"] or None,
                specialty_title=rp["specialty_title"] or None,
                group_name=wp.group_name,
                academic_year=self._academic_year(wp.year_begin, course_num),
                teacher_name=rp["teacher_name"],
                deputy_director_name=await self._deputy_director_doc_name(),
                cmk_chair_name=rp["cmk_chair_name"],
                created_by_id=user.id,
            )
            plan.lessons = self._build_lessons_for_course(wp, semesters, kinds)
            await self._repo.add(plan)
            created.append(plan)

        if not created:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Не удалось создать КТП",
            )
        await self._session.commit()
        result: list[CalendarPlanRead] = []
        for plan in created:
            refreshed = await self._repo.get_by_id(plan.id)
            if refreshed:
                result.append(self.to_read(refreshed))
        return result

    def to_read(self, plan: CalendarPlan) -> CalendarPlanRead:
        return CalendarPlanRead(
            id=plan.id,
            work_program_id=plan.work_program_id,
            course=plan.course,
            semesters=plan.semesters or [],
            discipline_code=plan.discipline_code,
            discipline_name=plan.discipline_name,
            specialty_code=plan.specialty_code,
            specialty_name=plan.specialty_name,
            specialty_title=plan.specialty_title,
            group_name=plan.group_name,
            academic_year=plan.academic_year,
            deputy_director_name=plan.deputy_director_name,
            teacher_name=plan.teacher_name,
            cmk_chair_name=plan.cmk_chair_name,
            has_docx=plan.docx_file_id is not None,
            has_pdf=plan.pdf_file_id is not None,
            docx_file_name=plan.docx_file.original_name if plan.docx_file else None,
            pdf_file_name=plan.pdf_file.original_name if plan.pdf_file else None,
            created_at=plan.created_at,
            updated_at=plan.updated_at,
        )

    async def get_detail(self, plan_id: uuid.UUID) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        await self._refresh_title_from_work_program(plan)
        kinds = self._kind_map(await self._get_settings_kinds())
        # Разделы/темы РП для группировки занятий (нумерация как в РП).
        wp = await self._get_work_program(plan.work_program_id)
        theme_numbers: dict[uuid.UUID, str] = {}
        section_numbers: dict[uuid.UUID, int] = {}
        section_by_theme: dict[uuid.UUID, tuple[str, str]] = {}
        theme_hours: dict[uuid.UUID, str] = {}
        section_hours_by_theme: dict[uuid.UUID, str] = {}
        section_ids: dict[uuid.UUID, uuid.UUID] = {}
        for section_index, section in enumerate(_ordered_sections(wp), start=1):
            section_hours_text = self._hours_text(
                {entry.kind: entry.hours for theme in section.themes for entry in theme.entries}
            )
            for theme_index, theme in enumerate(section.themes, start=1):
                theme_numbers[theme.id] = f"{section_index}.{theme_index}"
                section_by_theme[theme.id] = (section.title, theme.title)
                section_numbers[theme.id] = section_index
                section_ids[theme.id] = section.id
                theme_hours[theme.id] = self._hours_text(
                    {entry.kind: entry.hours for entry in theme.entries}
                )
                section_hours_by_theme[theme.id] = section_hours_text
        theme_available = self._theme_available_kinds(plan, wp, kinds)
        lessons: list[LessonRead] = []
        for lesson in sorted(plan.lessons, key=lambda x: x.position):
            kind = kinds.get(lesson.lesson_kind)
            section_title, theme_title = ("", "")
            section_number: int | None = None
            theme_number: str | None = None
            if lesson.source_theme_id is not None:
                section_title, theme_title = section_by_theme.get(lesson.source_theme_id, ("", ""))
                section_number = section_numbers.get(lesson.source_theme_id)
                theme_number = theme_numbers.get(lesson.source_theme_id)
            lessons.append(
                LessonRead(
                    id=lesson.id,
                    position=lesson.position,
                    lesson_number=lesson.lesson_number,
                    theme_title=lesson.theme_title,
                    hours=lesson.hours,
                    lesson_type=self._resolved_type_name(lesson, kind),
                    lesson_kind=lesson.lesson_kind,
                    goal=self._goal_text(lesson, kind) or None,
                    goal_data=lesson.goal_data,
                    homework=lesson.homework,
                    source_theme_id=lesson.source_theme_id,
                    source_entry_id=lesson.source_entry_id,
                    semester=lesson.semester,
                    work_number=lesson.work_number,
                    is_locked=lesson.is_locked,
                    rp_section_title=section_title or None,
                    rp_section_number=section_number,
                    rp_section_id=(
                        section_ids.get(lesson.source_theme_id) if lesson.source_theme_id else None
                    ),
                    rp_section_hours_text=(
                        section_hours_by_theme.get(lesson.source_theme_id)
                        if lesson.source_theme_id
                        else None
                    ),
                    rp_theme_title=theme_title or None,
                    rp_theme_number=theme_number,
                    rp_theme_hours_text=(
                        theme_hours.get(lesson.source_theme_id) if lesson.source_theme_id else None
                    ),
                    theme_available_kinds=(
                        []
                        if lesson.is_locked or lesson.source_theme_id is None
                        else theme_available.get(lesson.source_theme_id, [])
                    ),
                )
            )
        hours_table = await self._hours_table(plan, wp, kinds)
        attestation_plan, has_attestation = await self._attestation_plan(wp, plan.semesters or [])
        hours_mismatches = self._hours_mismatches(
            plan, wp, kinds, attestation_plan, has_attestation
        )
        theme_hours_status = self._theme_hours_status(plan, wp, kinds)
        section_hours_status = self._section_hours_status(plan, wp, kinds)
        base = self.to_read(plan)
        rp = self._rp_title_values(wp)
        values = base.model_dump()
        # Учебный год считается от года начала обучения и курса, а не берётся
        # из сохранённого значения: старые КТП тоже показываются по правилу.
        values["academic_year"] = (
            self._academic_year(wp.year_begin, plan.course) or base.academic_year
        )
        return CalendarPlanDetail(
            **values,
            lessons=lessons,
            hours_table=hours_table,
            hours_mismatches=hours_mismatches,
            theme_hours_status=theme_hours_status,
            section_hours_status=section_hours_status,
            linked_teacher_name=rp["teacher_name"],
            linked_deputy_director_name=await self._deputy_director_doc_name(),
            linked_cmk_chair_name=rp["cmk_chair_name"],
        )

    def _hour_sources_order(self, kinds: dict[str, dict[str, Any]]) -> list[str]:
        """Порядок источников часов: канонический сначала, затем остальные из настроек."""
        known = (
            "lecture_hours",
            "practice_hours",
            "lab_hours",
            "course_project_hours",
            "self_study_hours",
            "consultation_hours",
            "seminar_hours",
            "individual_hours",
        )
        present = {str(s) for k in kinds.values() for s in (k.get("hour_sources") or [])}
        return [s for s in known if s in present] + sorted(present - set(known))

    def _theme_available_kinds(
        self, plan: CalendarPlan, wp: WorkProgram, kinds: dict[str, dict[str, Any]]
    ) -> dict[uuid.UUID, list[str]]:
        """Виды занятий, доступные для темы: часы вида в РП минус выставленные.

        Доступны все виды, у которых отмечен источник часов с остатком
        (например, «Семинар» может проводиться за часы лекций).
        """
        result: dict[uuid.UUID, list[str]] = {}
        theme_plan: dict[uuid.UUID, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for section in _ordered_sections(wp):
            for theme in section.themes:
                for entry in theme.entries:
                    for source in self._entry_sources(entry.kind, kinds):
                        theme_plan[theme.id][source] += entry.hours
        sources_map = self._lesson_sources_map(plan, kinds)
        used: dict[uuid.UUID, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for lesson in plan.lessons:
            if lesson.source_theme_id is None:
                continue
            for source in sources_map.get(lesson.id, set()):
                used[lesson.source_theme_id][source] += lesson.hours
        for section in _ordered_sections(wp):
            for theme in section.themes:
                available: list[str] = []
                for source in self._hour_sources_order(kinds):
                    remaining = theme_plan[theme.id].get(source, 0) - used[theme.id].get(source, 0)
                    if remaining <= 0:
                        continue
                    for kind in kinds.values():
                        if source not in (kind.get("hour_sources") or []):
                            continue
                        code = str(kind["code"])
                        if code not in available:
                            available.append(code)
                result[theme.id] = available
        return result

    async def _refresh_title_from_work_program(
        self, plan: CalendarPlan, *, sync_signatures: bool = False
    ) -> None:
        """Синхронизировать служебные данные КТП с рабочей программой.

        Подписи (составитель, зам. директора, председатель ЦМК) заморожены на
        момент создания: обновляются только явно — кнопкой «Обновить» (сбросом
        к связанному значению), иначе при изменении источников в РП значение
        молча менялось бы и пользователь не видел разницу.
        """
        wp = await self._get_work_program(plan.work_program_id)
        rp = self._rp_title_values(wp)
        plan.discipline_code = rp["discipline_code"] or None
        plan.discipline_name = rp["discipline_name"]
        plan.specialty_code = rp["specialty_code"] or None
        plan.specialty_name = rp["specialty_name"] or None
        plan.specialty_title = rp["specialty_title"] or None
        plan.group_name = wp.group_name
        plan.academic_year = self._academic_year(wp.year_begin, plan.course)
        if sync_signatures:
            if not plan.teacher_overridden:
                plan.teacher_name = rp["teacher_name"]
            if not plan.cmk_overridden:
                plan.cmk_chair_name = rp["cmk_chair_name"]
            if not plan.deputy_overridden:
                plan.deputy_director_name = await self._deputy_director_doc_name()

        # Для уроков, созданных до миграции 0043, восстановить семестр из РП.
        semester_by_theme: dict[uuid.UUID, int] = {}
        for section in _ordered_sections(wp):
            for theme in section.themes:
                semester_by_theme[theme.id] = section.semester
        for lesson in plan.lessons:
            if lesson.semester is None and lesson.source_theme_id is not None:
                lesson.semester = semester_by_theme.get(lesson.source_theme_id)

        await self._ensure_attestation_lessons(plan, wp)
        # Сохранить синхронизированные значения и перечитать атрибуты плана
        # (after commit server-side updated_at инвалидирует атрибуты).
        await self._session.commit()
        await self._session.refresh(plan)

    async def _ensure_attestation_lessons(self, plan: CalendarPlan, wp: WorkProgram) -> None:
        """Создать/обновить блокированные занятия аттестации (диф. зачет, зачет).

        Занятия ставятся в конце своего семестра. Часы: из аттестационных часов
        семестра учебного плана, а при их отсутствии — из переноса последней
        лекции в диф. зачет (логика рабочей программы). Экзамен и «Другое» в
        часах КТП не участвуют: в таблице занятий их нет, в таблице часов они
        показываются отдельными строками (см. `_display_attestation_hours`).
        """
        controls = (
            (
                await self._session.execute(
                    select(DisciplineControl)
                    .join(
                        DisciplineSemester, DisciplineControl.semester_id == DisciplineSemester.id
                    )
                    .where(DisciplineControl.discipline_id == wp.discipline_id)
                )
            )
            .scalars()
            .all()
        )
        semester_by_id = {s.id: s for s in wp.discipline.semesters}
        created_new = False

        # Вид занятий курсового проектирования определяется типом, указанным
        # в рабочей программе («Курсовой проект» или «Курсовая работа»):
        # выравниваем сохранённые занятия. Сами занятия добавляются при
        # создании КТП и редактируются пользователем (создание/удаление/часы).
        applicable_kind = self._course_project_kind_code(wp)
        for lesson in plan.lessons:
            if (
                not lesson.is_locked
                and lesson.source_theme_id is None
                and lesson.lesson_kind in COURSE_PROJECT_KIND_CODES
                and lesson.lesson_kind != applicable_kind
            ):
                lesson.lesson_kind = applicable_kind

        attestation_total = int(wp.discipline.attestation_hours or 0)
        moved_by_semester: dict[int, int] = {}
        if attestation_total <= 0:
            moved_by_field_semester: dict[uuid.UUID, dict[str, int]] = defaultdict(
                lambda: defaultdict(int)
            )
            for control in controls:
                if control.control_type != DIFF_CREDIT_CONTROL_TYPE:
                    continue
                semester = semester_by_id.get(control.semester_id)
                if semester is None or int(semester.attestation_hours or 0) > 0:
                    continue
                for field in ("lecture_hours", "practice_hours", "lab_hours"):
                    available = int(getattr(semester, field) or 0)
                    if available > 0:
                        moved_by_field_semester[semester.id][field] = min(2, available)
                        break
            for semester_id, moved in moved_by_field_semester.items():
                semester = semester_by_id.get(semester_id)
                if semester is not None:
                    moved_by_semester[semester.number] = sum(moved.values())

        attestation_kinds = {
            DIFF_CREDIT_CONTROL_TYPE: "diff_credit",
            CREDIT_CONTROL_TYPE: "credit",
        }
        for control in controls:
            kind_code = attestation_kinds.get(control.control_type)
            if kind_code is None:
                continue
            semester = semester_by_id.get(control.semester_id)
            if semester is None or semester.number not in (plan.semesters or []):
                continue
            exists = any(
                lesson.lesson_kind == kind_code and lesson.semester == semester.number
                for lesson in plan.lessons
            )
            if exists:
                continue
            hours = 0
            if int(semester.attestation_hours or 0) > 0:
                # Часы аттестации семестра распределяются по типам поровну.
                types_in_semester = [
                    c
                    for c in controls
                    if semester_by_id.get(c.semester_id) is semester
                    and c.control_type in attestation_kinds
                ]
                hours = int(semester.attestation_hours or 0) // max(1, len(types_in_semester))
            else:
                hours = moved_by_semester.get(semester.number, 0)
            lesson = CalendarPlanLesson(
                position=0,
                lesson_number=0,
                theme_title=str(CONTROL_TYPES.get(control.control_type, "")),
                hours=hours,
                lesson_kind=kind_code,
                lesson_type="Промежуточная аттестация",
                goal=None,
                homework=None,
                source_theme_id=None,
                source_entry_id=None,
                semester=semester.number,
                work_number=None,
                is_locked=True,
            )
            plan.lessons.append(lesson)
            created_new = True

        # Отображаемые пункты аттестации (экзамен, «Другое») больше не создаются:
        # они показываются строками таблицы часов, а не занятиями. Ранее
        # созданные такие строки (без вида) удаляем.
        display_only = [
            lesson for lesson in plan.lessons if lesson.is_locked and lesson.lesson_kind == ""
        ]
        for lesson in display_only:
            plan.lessons.remove(lesson)
        if created_new or display_only:
            self._reorder_course_lessons(
                list(plan.lessons),
                plan.semesters or [],
                self._kind_map(await self._get_settings_kinds()),
            )
            await self._session.commit()

    # Плановые часы РП по типам (источник — элементы тематического плана).

    _SEMESTER_FIELD_BY_SOURCE: ClassVar[dict[str, str]] = {
        "lecture_hours": "lecture_hours",
        "practice_hours": "practice_hours",
        "lab_hours": "lab_hours",
        "self_study_hours": "self_study_hours",
        "consultation_hours": "consultation_hours",
        "course_project_hours": "course_project_hours",
        "individual_hours": "individual_hours",
        "seminar_hours": "seminar_hours",
        "group_hours": "group_hours",
    }

    # Aggregate-поля учебного плана (дисциплины) по типам часов.
    _AGGREGATE_FIELD_BY_SOURCE: ClassVar[dict[str, str]] = {
        "lecture_hours": "theory_hours",
        "practice_hours": "practice_hours",
        "lab_hours": "lab_hours",
        "self_study_hours": "self_study_hours",
        "consultation_hours": "consultation_hours",
        "course_project_hours": "course_project_hours",
        "individual_hours": "individual_hours",
        "seminar_hours": "seminar_hours",
        "group_hours": "group_hours",
    }

    _ENTRY_KIND_LABELS: ClassVar[dict[str, str]] = {
        "lecture": "Лекции",
        "practice": "Практические",
        "lab": "Лабораторные",
        "self_study": "Самостоятельная работа",
        "individual_project": "Курсовой проект",
    }

    def _entry_sources(self, entry_kind: str, kinds: dict[str, dict[str, Any]]) -> list[str]:
        """Типы часов, соответствующие виду занятия в элементе темы РП."""
        mapped = ENTRY_KIND_TO_LESSON_KIND.get(entry_kind, entry_kind)
        kind = kinds.get(mapped)
        if kind is None:
            kind = next(
                (k for k in _default_kinds() if k["code"] == mapped),
                None,
            )
        if kind is None:
            return []
        return [str(s) for s in (kind.get("hour_sources") or [])]

    def _plan_hours(
        self, wp: WorkProgram, semesters: list[int], kinds: dict[str, dict[str, Any]]
    ) -> dict[str, dict[int, int]]:
        """Плановые часы по типам и семестрам — строго из учебного плана.

        Учебный план задаёт дисциплине часы по типам (aggregate-поля дисциплины):
        тип без часов в учебном плане в таблицу не попадает. Разбивку по
        семестрам дают часы элементов тематического плана РП; для видов без
        элементов (консультации и т.п.) — строка семестра учебного плана.
        """
        plan: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        has_entry: set[tuple[str, int]] = set()
        for section in _ordered_sections(wp):
            if section.semester not in semesters:
                continue
            for theme in section.themes:
                for entry in theme.entries:
                    if entry.kind == "content" or entry.hours <= 0:
                        continue
                    for source in self._entry_sources(entry.kind, kinds):
                        plan[source][section.semester] += entry.hours
                        has_entry.add((source, section.semester))
        # Типы, которых нет в учебном плане (aggregate=0), удаляются целиком:
        # например, часы курсового проектирования отсутствуют в УП для
        # некоторых дисциплин и не должны показываться.
        for source in list(plan.keys()):
            aggregate = getattr(
                wp.discipline, self._AGGREGATE_FIELD_BY_SOURCE.get(source, ""), None
            )
            if not aggregate or int(aggregate) <= 0:
                plan.pop(source, None)
        by_number = {s.number: s for s in wp.discipline.semesters}
        for source in set(plan.keys()) | set(self._SEMESTER_FIELD_BY_SOURCE):
            aggregate = getattr(
                wp.discipline, self._AGGREGATE_FIELD_BY_SOURCE.get(source, ""), None
            )
            if not aggregate or int(aggregate) <= 0:
                continue
            field = self._SEMESTER_FIELD_BY_SOURCE.get(source)
            for sem in semesters:
                if (source, sem) in has_entry:
                    continue
                data = by_number.get(sem)
                value = getattr(data, field, None) if field and data is not None else None
                if value:
                    plan[source][sem] = int(value)
        return plan

    def _used_hours(
        self, plan: CalendarPlan, kinds: dict[str, dict[str, Any]]
    ) -> dict[str, dict[int, int]]:
        """Часы, фактически выставленные в занятиях КТП, по типам и семестрам."""
        used: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        sources_map = self._lesson_sources_map(plan, kinds)
        for lesson in plan.lessons:
            sem = lesson.semester
            if sem is None:
                continue
            for source in sources_map.get(lesson.id, set()):
                used[source][sem] += lesson.hours
        return used

    _HOURS_ROW_ORDER: ClassVar[tuple[str, ...]] = (
        "lecture_hours",
        "practice_hours",
        "lab_hours",
        "course_project_hours",
        "self_study_hours",
        "attestation",
        "consultation_hours",
    )

    def _course_project_kind_code(self, wp: WorkProgram) -> str:
        """Вид занятия курсового проектирования по типу, указанному в РП."""
        attestation_type = (wp.hours or {}).get("attestation_type")
        return "course_work" if attestation_type == "работа" else "course_project"

    def _course_project_label(self, wp: WorkProgram) -> str:
        """Название строки курсового проектирования: как в часах РП, иначе по типу."""
        for row in (wp.hours or {}).get("rows") or []:
            if isinstance(row, dict) and row.get("key") == "course_project":
                label = row.get("label")
                if label:
                    return str(label)
        attestation_type = (wp.hours or {}).get("attestation_type")
        if attestation_type == "работа":
            return "Курсовая работа"
        if attestation_type == "проект":
            return "Курсовой проект"
        return "Курсовое проектирование"

    async def _attestation_plan(
        self, wp: WorkProgram, semesters: list[int]
    ) -> tuple[dict[int, int], bool]:
        """Плановые часы промежуточной аттестации по семестрам.

        В часах КТП учитываются только зачет и дифференцированный зачет:
        семестры, где аттестация — экзамен или «другое», в план не попадают.
        Если в учебном плане заданы аттестационные часы — по семестрам;
        иначе по переносу последней лекции в диф. зачет. Возвращает
        {номер семестра: часы} и признак наличия часов аттестации.
        """
        controls_result = await self._session.execute(
            select(DisciplineControl)
            .join(DisciplineSemester, DisciplineControl.semester_id == DisciplineSemester.id)
            .where(DisciplineControl.discipline_id == wp.discipline_id)
        )
        controls = list(controls_result.scalars().all())
        semester_by_id = {s.id: s for s in wp.discipline.semesters}
        total = int(wp.discipline.attestation_hours or 0)
        plan: dict[int, int] = {}
        relevant_semesters: set[int] = {
            semester_by_id[control.semester_id].number
            for control in controls
            if control.control_type in (DIFF_CREDIT_CONTROL_TYPE, CREDIT_CONTROL_TYPE)
            and control.semester_id in semester_by_id
        }
        relevant_semesters &= {s.number for s in wp.discipline.semesters}
        if total > 0:
            if relevant_semesters:
                semester_hours = {
                    semester.number: int(semester.attestation_hours or 0)
                    for semester in wp.discipline.semesters
                    if semester.number in relevant_semesters
                }
                if any(semester_hours.values()):
                    plan = {number: hours for number, hours in semester_hours.items() if hours}
                else:
                    # Часы аттестации не заданы по семестрам: распределяем поровну
                    # по семестрам с зачетом/диф. зачетом.
                    types_by_semester: dict[int, int] = defaultdict(int)
                    for control in controls:
                        if control.control_type not in (
                            DIFF_CREDIT_CONTROL_TYPE,
                            CREDIT_CONTROL_TYPE,
                        ):
                            continue
                        semester = semester_by_id.get(control.semester_id)
                        if semester is not None and semester.number in semesters:
                            types_by_semester[semester.number] += 1
                    share, extra = divmod(total, max(1, len(types_by_semester)))
                    for index, number in enumerate(sorted(types_by_semester)):
                        plan[number] = share + (1 if index < extra else 0)
            # Иначе аттестация — экзамен или «Другое»: в часы КТП не входит,
            # план не формируется (строки-«консультации» показывают их отдельно).
        else:
            moved_by_field_semester: dict[uuid.UUID, dict[str, int]] = defaultdict(
                lambda: defaultdict(int)
            )
            for control in controls:
                if control.control_type != DIFF_CREDIT_CONTROL_TYPE:
                    continue
                semester = semester_by_id.get(control.semester_id)
                if semester is None or int(semester.attestation_hours or 0) > 0:
                    continue
                for field in ("lecture_hours", "practice_hours", "lab_hours"):
                    available = int(getattr(semester, field) or 0)
                    if available > 0:
                        moved_by_field_semester[semester.id][field] = min(2, available)
                        break
            for semester_id, moved in moved_by_field_semester.items():
                semester = semester_by_id.get(semester_id)
                if semester is not None and semester.number in semesters:
                    plan[semester.number] = sum(moved.values())
        has_hours = bool(plan)
        return plan, has_hours

    async def _display_attestation_hours(
        self, wp: WorkProgram, semesters: list[int]
    ) -> list[tuple[str, dict[int, int]]]:
        """Часы аттестации, не учитываемой в КТП (экзамен, «Другое»), по семестрам.

        Показываются в таблице часов отдельными строками целиком — как
        консультации: на генерацию и сверку часов не влияют. Семестры, где
        есть зачет/диф. зачет, уже учтены в строке «Промежуточная аттестация»
        и здесь не повторяются.
        """
        controls_result = await self._session.execute(
            select(DisciplineControl)
            .join(DisciplineSemester, DisciplineControl.semester_id == DisciplineSemester.id)
            .where(DisciplineControl.discipline_id == wp.discipline_id)
        )
        controls = list(controls_result.scalars().all())
        semester_by_id = {s.id: s for s in wp.discipline.semesters}
        accounted_semesters = {
            semester_by_id[control.semester_id].number
            for control in controls
            if control.control_type in (DIFF_CREDIT_CONTROL_TYPE, CREDIT_CONTROL_TYPE)
            and control.semester_id in semester_by_id
        }
        rows: dict[str, dict[int, int]] = {}
        for control in controls:
            if control.control_type not in DISPLAY_ONLY_CONTROL_TYPES:
                continue
            semester = semester_by_id.get(control.semester_id)
            if semester is None or semester.number not in semesters:
                continue
            if semester.number in accounted_semesters:
                continue
            label = str(CONTROL_TYPES.get(control.control_type, ""))
            rows.setdefault(label, {})[semester.number] = int(semester.attestation_hours or 0)
        return list(rows.items())

    def _hours_row_labels(self, wp: WorkProgram) -> dict[str, str]:
        return {
            "lecture_hours": "Занятия на уроках",
            "practice_hours": "Практические занятия",
            "lab_hours": "Лабораторные занятия",
            "course_project_hours": self._course_project_label(wp),
            "self_study_hours": "Самостоятельная работа",
            "attestation": "Промежуточная аттестация",
            "consultation_hours": "Консультации",
        }

    async def _hours_table(
        self, plan: CalendarPlan, wp: WorkProgram, kinds: dict[str, dict[str, Any]]
    ) -> list[HoursTableRow]:
        """Сводная таблица: план из РП против выставленного в КТП."""
        attestation_plan, has_attestation = await self._attestation_plan(wp, plan.semesters or [])
        display_attestation = await self._display_attestation_hours(wp, plan.semesters or [])
        return self._hours_table_rows(
            plan, wp, kinds, attestation_plan, has_attestation, display_attestation
        )

    def _hours_table_rows(
        self,
        plan: CalendarPlan,
        wp: WorkProgram,
        kinds: dict[str, dict[str, Any]],
        attestation_plan: dict[int, int],
        has_attestation: bool,
        display_attestation: list[tuple[str, dict[int, int]]] | None = None,
    ) -> list[HoursTableRow]:
        semesters = plan.semesters or []
        plan_hours = self._plan_hours(wp, semesters, kinds)
        used_hours = self._used_hours(plan, kinds)
        labels = self._hours_row_labels(wp)

        def make_row(
            source: str, plan_map: dict[int, int], used_map: dict[int, int], split: bool
        ) -> HoursTableRow:
            cells = [
                HoursTableCell(
                    semester=sem,
                    plan=plan_map.get(sem, 0),
                    used=used_map.get(sem, 0),
                )
                for sem in semesters
            ]
            total_plan = sum(cell.plan for cell in cells)
            total_used = sum(cell.used for cell in cells)
            return HoursTableRow(
                source=source,
                label=labels.get(source, source),
                cells=cells,
                total_plan=total_plan,
                total_used=total_used,
                exceeded=split and any(cell.used > cell.plan for cell in cells),
                underfilled=split and any(cell.used < cell.plan for cell in cells),
                split=split,
            )

        rows: list[HoursTableRow] = []
        for source in self._HOURS_ROW_ORDER:
            if source == "attestation":
                locked_used: dict[int, int] = defaultdict(int)
                for lesson in plan.lessons:
                    if (
                        lesson.is_locked
                        and lesson.lesson_kind in ATTESTATION_KIND_CODES
                        and lesson.semester is not None
                    ):
                        locked_used[lesson.semester] += lesson.hours
                if not has_attestation and not locked_used:
                    continue
                rows.append(make_row(source, attestation_plan, dict(locked_used), True))
                continue
            plan_map = plan_hours.get(source, {})
            used_map = used_hours.get(source, {})
            if not plan_map and not used_map:
                continue
            # Консультации не распределяются — часы показываются целиком.
            rows.append(make_row(source, plan_map, used_map, source != "consultation_hours"))
        # Экзамен и «Другое» — отдельными строками целиком, как консультации:
        # они не участвуют в часах КТП и не подсвечиваются.
        for label, cells_map in display_attestation or []:
            if not any(cells_map.values()):
                continue
            rows.append(make_row(label, cells_map, {}, False))
        return rows

    def _hours_mismatches(
        self,
        plan: CalendarPlan,
        wp: WorkProgram,
        kinds: dict[str, dict[str, Any]],
        attestation_plan: dict[int, int],
        has_attestation: bool,
    ) -> list[str]:
        """Расхождения выставленных часов с планом — по типам и семестрам.

        Консультации не распределяются по занятиям и не проверяются. Пустой
        список означает, что КТП можно формировать.
        """
        semesters = plan.semesters or []
        plan_hours = self._plan_hours(wp, semesters, kinds)
        used_hours = self._used_hours(plan, kinds)
        labels = self._hours_row_labels(wp)
        mismatches: list[str] = []
        for source in self._HOURS_ROW_ORDER:
            if source == "consultation_hours":
                continue
            if source == "attestation":
                plan_map = attestation_plan
                used_map: dict[int, int] = defaultdict(int)
                for lesson in plan.lessons:
                    if (
                        lesson.is_locked
                        and lesson.lesson_kind in ATTESTATION_KIND_CODES
                        and lesson.semester is not None
                    ):
                        used_map[lesson.semester] += lesson.hours
                if not has_attestation and not used_map:
                    continue
            else:
                plan_map = plan_hours.get(source, {})
                used_map = used_hours.get(source, {})
                if not plan_map and not used_map:
                    continue
            label = labels.get(source, source)
            for sem in sorted(set(plan_map) | set(used_map)):
                planned = int(plan_map.get(sem, 0))
                actual = int(used_map.get(sem, 0))
                if planned != actual:
                    mismatches.append(
                        f"{label} (семестр {sem}): по плану {planned} ч, выставлено {actual} ч"
                    )
        return mismatches

    def _theme_source_labels(self) -> dict[str, str]:
        """Короткие подписи видов часов для строки темы (как в РП)."""
        return {
            "lecture_hours": "Лекции",
            "practice_hours": "Практические",
            "lab_hours": "Лабораторные",
            "self_study_hours": "Самостоятельная работа",
            "course_project_hours": "Курсовой проект",
            "consultation_hours": "Консультации",
            "seminar_hours": "Семинары",
            "individual_hours": "Индивидуальные занятия",
            "group_hours": "Групповые занятия",
        }

    def _theme_hours_maps(
        self, plan: CalendarPlan, wp: WorkProgram, kinds: dict[str, dict[str, Any]]
    ) -> tuple[
        dict[uuid.UUID, dict[str, int]], dict[uuid.UUID, dict[str, int]], dict[uuid.UUID, uuid.UUID]
    ]:
        """План и выставлено по каждой теме и виду часов; тема -> её раздел."""
        theme_plan: dict[uuid.UUID, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        theme_to_section: dict[uuid.UUID, uuid.UUID] = {}
        for section in _ordered_sections(wp):
            for theme in section.themes:
                theme_to_section[theme.id] = section.id
                for entry in theme.entries:
                    for source in self._entry_sources(entry.kind, kinds):
                        theme_plan[theme.id][source] += entry.hours
        theme_used: dict[uuid.UUID, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        sources_map = self._lesson_sources_map(plan, kinds)
        for lesson in plan.lessons:
            if lesson.source_theme_id is None:
                continue
            for source in sources_map.get(lesson.id, set()):
                theme_used[lesson.source_theme_id][source] += lesson.hours
        return theme_plan, theme_used, theme_to_section

    def _status_cells(
        self,
        plan_map: dict[str, int],
        used_map: dict[str, int],
        labels: dict[str, str],
        kinds: dict[str, dict[str, Any]],
    ) -> list[ThemeHoursCell]:
        """Ячейки «план / выставлено» по видам часов в порядке сводной таблицы."""
        return [
            ThemeHoursCell(
                source=source,
                label=labels.get(source, source),
                plan=plan_map.get(source, 0),
                used=used_map.get(source, 0),
            )
            for source in self._hour_sources_order(kinds)
            if plan_map.get(source, 0) > 0 or used_map.get(source, 0) > 0
        ]

    def _theme_hours_status(
        self, plan: CalendarPlan, wp: WorkProgram, kinds: dict[str, dict[str, Any]]
    ) -> list[ThemeHoursStatus]:
        """Часы каждой темы РП по видам: план из записей и выставлено в занятиях.

        Сравнение идёт по каждому виду часов отдельно, как в сводной таблице:
        перебор по одному виду не маскируется недобором по другому.
        """
        theme_plan, theme_used, _ = self._theme_hours_maps(plan, wp, kinds)
        labels = self._theme_source_labels()
        result: list[ThemeHoursStatus] = []
        for section in _ordered_sections(wp):
            for theme in section.themes:
                cells = self._status_cells(
                    theme_plan[theme.id], theme_used[theme.id], labels, kinds
                )
                if not cells:
                    continue
                result.append(
                    ThemeHoursStatus(
                        theme_id=theme.id,
                        underfilled=any(cell.used < cell.plan for cell in cells),
                        exceeded=any(cell.used > cell.plan for cell in cells),
                        cells=cells,
                    )
                )
        return result

    def _section_hours_status(
        self, plan: CalendarPlan, wp: WorkProgram, kinds: dict[str, dict[str, Any]]
    ) -> list[SectionHoursStatus]:
        """Часы каждого раздела РП по видам: сумма планов и выставленного по его темам."""
        theme_plan, theme_used, theme_to_section = self._theme_hours_maps(plan, wp, kinds)
        labels = self._theme_source_labels()
        section_plan: dict[uuid.UUID, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        section_used: dict[uuid.UUID, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for theme_id, section_id in theme_to_section.items():
            for source, hours in theme_plan[theme_id].items():
                section_plan[section_id][source] += hours
            for source, hours in theme_used[theme_id].items():
                section_used[section_id][source] += hours
        result: list[SectionHoursStatus] = []
        for section in _ordered_sections(wp):
            cells = self._status_cells(
                section_plan[section.id], section_used[section.id], labels, kinds
            )
            if not cells:
                continue
            result.append(
                SectionHoursStatus(
                    section_id=section.id,
                    underfilled=any(cell.used < cell.plan for cell in cells),
                    exceeded=any(cell.used > cell.plan for cell in cells),
                    cells=cells,
                )
            )
        return result

    def _lesson_sources_map(
        self, plan: CalendarPlan, kinds: dict[str, dict[str, Any]]
    ) -> dict[uuid.UUID, set[str]]:
        result: dict[uuid.UUID, set[str]] = {}
        for lesson in plan.lessons:
            kind = kinds.get(lesson.lesson_kind)
            result[lesson.id] = {str(s) for s in ((kind or {}).get("hour_sources") or [])}
        return result

    def _used_hours_in_theme(
        self,
        plan: CalendarPlan,
        lesson: CalendarPlanLesson,
        source: str,
        kinds: dict[str, dict[str, Any]],
    ) -> int:
        """Сумма часов занятий той же темы (семестра), использующих этот тип часов."""
        sources_map = self._lesson_sources_map(plan, kinds)
        total = 0
        for other in plan.lessons:
            if other.source_theme_id != lesson.source_theme_id:
                continue
            if other.semester != lesson.semester:
                continue
            if other.id == lesson.id:
                continue
            if source in sources_map.get(other.id, set()):
                total += other.hours
        return total

    async def create_lesson(
        self, plan_id: uuid.UUID, payload: LessonCreatePayload
    ) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        kinds = self._kind_map(await self._get_settings_kinds())
        if payload.lesson_kind in ("diff_credit", "credit"):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Вид занятия аттестации нельзя выбрать вручную",
            )
        if payload.lesson_kind:
            kind = kinds.get(payload.lesson_kind)
            if kind is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Неизвестный вид занятия",
                )
        # Определяем тему, к которой относится новое занятие.
        ordered = sorted(plan.lessons, key=lambda x: x.position)
        anchor = None
        if payload.after_lesson_id is not None:
            anchor = next((item for item in ordered if item.id == payload.after_lesson_id), None)
            if anchor is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Занятие для вставки не найдено",
                )
        wp = await self._get_work_program(plan.work_program_id)
        hours = payload.hours
        kind_code = payload.lesson_kind
        if kind_code in COURSE_PROJECT_KIND_CODES:
            # Занятие курсового проектирования: без темы РП, вид определяется
            # типом, указанным в РП, семестр можно указать в запросе.
            kind_code = self._course_project_kind_code(wp)
            semester = payload.semester or (
                anchor.semester if anchor is not None and not anchor.is_locked else None
            )
            if semester is None:
                semester = plan.semesters[0] if plan.semesters else None
            if semester is None or semester not in (plan.semesters or []):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Не удалось определить семестр занятия курсового проектирования",
                )
            theme_id = None
            if not hours:
                hours = 1
        else:
            semester = (
                anchor.semester
                if anchor is not None
                else (plan.semesters[0] if plan.semesters else None)
            )
            theme_id = anchor.source_theme_id if anchor is not None else None
            if theme_id is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Занятие можно добавить только внутри темы из рабочей программы",
                )
            if not kind_code:
                # Вид занятия — по доступным часам темы (порядок источников — как в настройках).
                kind_code, remaining = self._pick_available_kind(wp, plan, theme_id, ordered, kinds)
                # Указанные в запросе часы не перебиваем остатком темы.
                if not hours:
                    hours = remaining
        lesson = CalendarPlanLesson(
            position=0,
            lesson_number=0,
            theme_title=payload.theme_title,
            hours=hours,
            lesson_kind=kind_code,
            lesson_type=payload.lesson_type or self._default_type_name(kinds.get(kind_code)),
            goal=None,
            goal_data=payload.goal_data,
            homework=payload.homework,
            source_theme_id=theme_id,
            semester=semester,
        )
        index = ordered.index(anchor) + 1 if anchor is not None else len(ordered)
        ordered.insert(index, lesson)
        plan.lessons.append(lesson)
        self._reorder_course_lessons(list(plan.lessons), plan.semesters or [], kinds)
        if hours and hours > 0:
            await self._validate_new_hours(plan, lesson, hours)
        await self._clear_generated_files(plan)
        await self._session.commit()
        return await self.get_detail(plan_id)

    def _pick_available_kind(
        self,
        wp: WorkProgram,
        plan: CalendarPlan,
        theme_id: uuid.UUID,
        ordered: list[CalendarPlanLesson],
        kinds: dict[str, dict[str, Any]],
    ) -> tuple[str, int]:
        """Вид занятия по остатку часов темы (порядок источников — как в настройках)."""
        theme_plan: dict[str, int] = defaultdict(int)
        theme = next((t for s in _ordered_sections(wp) for t in s.themes if t.id == theme_id), None)
        if theme is not None:
            for entry in theme.entries:
                for source in self._entry_sources(entry.kind, kinds):
                    theme_plan[source] += entry.hours
        sources_map = self._lesson_sources_map(plan, kinds)
        used: dict[str, int] = defaultdict(int)
        for lesson in ordered:
            if lesson.source_theme_id != theme_id:
                continue
            for source in sources_map.get(lesson.id, set()):
                used[source] += lesson.hours
        for source in self._hour_sources_order(kinds):
            remaining = theme_plan.get(source, 0) - used.get(source, 0)
            if remaining <= 0:
                continue
            kind = next(
                (k for k in kinds.values() if source in (k.get("hour_sources") or [])),
                None,
            )
            if kind is None:
                continue
            return str(kind["code"]), remaining
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="В теме нет свободных часов: сначала разбейте существующее занятие",
        )

    async def split_lesson(
        self, plan_id: uuid.UUID, lesson_id: uuid.UUID, payload: LessonSplitPayload
    ) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        lesson = await self._repo.get_lesson(plan_id, lesson_id)
        if lesson is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Занятие не найдено",
            )
        if lesson.is_locked:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Занятие аттестации разбивать нельзя",
            )
        if payload.hours >= lesson.hours:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(f"В новую строку можно выделить от 1 до {lesson.hours - 1} ч"),
            )
        ordered = sorted(plan.lessons, key=lambda x: x.position)
        index = ordered.index(lesson) + 1
        split = CalendarPlanLesson(
            position=0,
            lesson_number=0,
            theme_title=lesson.theme_title,
            hours=payload.hours,
            lesson_kind=lesson.lesson_kind,
            goal=lesson.goal,
            goal_data=lesson.goal_data,
            homework=None,
            source_theme_id=lesson.source_theme_id,
            source_entry_id=lesson.source_entry_id,
            semester=lesson.semester,
            work_number=None,
        )
        lesson.hours -= payload.hours
        ordered.insert(index, split)
        plan.lessons.append(split)
        self._reassign_positions(ordered)
        self._recompute_numbers(ordered, self._kind_map(await self._get_settings_kinds()))
        await self._clear_generated_files(plan)
        await self._session.commit()
        return await self.get_detail(plan_id)

    async def delete_lesson(self, plan_id: uuid.UUID, lesson_id: uuid.UUID) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        lesson = await self._repo.get_lesson(plan_id, lesson_id)
        if lesson is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Занятие не найдено",
            )
        if lesson.is_locked:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Занятие аттестации удалять нельзя",
            )
        await self._session.delete(lesson)
        await self._session.flush()
        ordered = sorted(plan.lessons, key=lambda x: x.position)
        self._reassign_positions(ordered)
        self._recompute_numbers(ordered, self._kind_map(await self._get_settings_kinds()))
        await self._clear_generated_files(plan)
        await self._session.commit()
        return await self.get_detail(plan_id)

    async def move_lesson(
        self, plan_id: uuid.UUID, lesson_id: uuid.UUID, payload: LessonMovePayload
    ) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        ordered = sorted(plan.lessons, key=lambda x: x.position)
        index = next((i for i, item in enumerate(ordered) if item.id == lesson_id), None)
        if index is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Занятие не найдено",
            )
        if ordered[index].is_locked:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Занятие аттестации перемещать нельзя",
            )
        target_index = index - 1 if payload.direction == "up" else index + 1
        if target_index < 0 or target_index >= len(ordered):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Занятие уже в крайнем положении",
            )
        target = ordered[target_index]
        if target.is_locked:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Перемещать занятие можно только между обычными занятиями",
            )
        moving_project = (
            ordered[index].source_theme_id is None
            and ordered[index].lesson_kind in COURSE_PROJECT_KIND_CODES
        )
        target_project = (
            target.source_theme_id is None and target.lesson_kind in COURSE_PROJECT_KIND_CODES
        )
        if moving_project != target_project:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Перемещать занятие можно только внутри своего блока занятий",
            )
        if not moving_project and target.source_theme_id != ordered[index].source_theme_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Перемещать занятие можно только в пределах его темы",
            )
        ordered[index], ordered[target_index] = ordered[target_index], ordered[index]
        self._reassign_positions(ordered)
        self._recompute_numbers(ordered, self._kind_map(await self._get_settings_kinds()))
        await self._clear_generated_files(plan)
        await self._session.commit()
        return await self.get_detail(plan_id)

    def _reassign_positions(self, ordered: list[CalendarPlanLesson]) -> None:
        for position, lesson in enumerate(ordered):
            lesson.position = position

    async def _validate_new_hours(
        self, plan: CalendarPlan, lesson: CalendarPlanLesson, hours: int
    ) -> None:
        """Лимиты часов для нового занятия: тема и семестр (по плану РП)."""
        kinds = self._kind_map(await self._get_settings_kinds())
        kind = kinds.get(lesson.lesson_kind)
        sources = [str(s) for s in ((kind or {}).get("hour_sources") or [])] or [lesson.lesson_kind]
        wp = await self._get_work_program(plan.work_program_id)
        # Тема: часы элементов этой темы по типу.
        if lesson.source_theme_id is not None:
            theme = next(
                (
                    t
                    for s in _ordered_sections(wp)
                    for t in s.themes
                    if t.id == lesson.source_theme_id
                ),
                None,
            )
            if theme is not None:
                theme_totals: dict[str, int] = defaultdict(int)
                for entry in theme.entries:
                    for source in self._entry_sources(entry.kind, kinds):
                        theme_totals[source] += entry.hours
                sources_map = self._lesson_sources_map(plan, kinds)
                used_in_theme: dict[str, int] = defaultdict(int)
                for other in plan.lessons:
                    if other.source_theme_id != lesson.source_theme_id:
                        continue
                    if other.id == lesson.id:
                        continue
                    for source in sources_map.get(other.id, set()):
                        used_in_theme[source] += other.hours
                for source in sources:
                    limit = theme_totals.get(source, 0)
                    if limit <= 0:
                        continue
                    if used_in_theme[source] + hours > limit:
                        label = HOUR_SOURCE_RU.get(source, source)
                        raise HTTPException(
                            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=(
                                f"Превышены часы темы: {label} "
                                f"({used_in_theme[source] + hours} из {limit} ч)"
                            ),
                        )
        # Семестр: плановые часы по типам.
        if lesson.semester is not None:
            plan_hours = self._plan_hours(wp, plan.semesters or [], kinds)
            used_hours = self._used_hours(plan, kinds)
            for source in sources:
                limit = plan_hours.get(source, {}).get(lesson.semester, 0)
                if limit <= 0:
                    continue
                used = used_hours.get(source, {}).get(lesson.semester, 0)
                if used + hours > limit:
                    label = HOUR_SOURCE_RU.get(source, source)
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(f"Превышены часы семестра: {label} ({used + hours} из {limit} ч)"),
                    )

    async def update(self, plan_id: uuid.UUID, payload: CalendarPlanUpdate) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        fields = payload.model_fields_set
        if payload.reset_teacher:
            plan.teacher_overridden = False
        if payload.reset_deputy:
            plan.deputy_overridden = False
        if payload.reset_cmk:
            plan.cmk_overridden = False
        if payload.reset_teacher or payload.reset_deputy or payload.reset_cmk:
            # Кнопка «Обновить»: вернуть значение по связи из рабочей программы.
            await self._refresh_title_from_work_program(plan, sync_signatures=True)
        if "teacher_name" in fields and not payload.reset_teacher:
            plan.teacher_name = payload.teacher_name
            plan.teacher_overridden = True
        if "deputy_director_name" in fields and not payload.reset_deputy:
            plan.deputy_director_name = payload.deputy_director_name
            plan.deputy_overridden = True
        if "cmk_chair_name" in fields and not payload.reset_cmk:
            plan.cmk_chair_name = payload.cmk_chair_name
            plan.cmk_overridden = True
        await self._clear_generated_files(plan)
        await self._session.commit()
        return await self.get_detail(plan_id)

    async def update_lesson(
        self, plan_id: uuid.UUID, lesson_id: uuid.UUID, payload: LessonPartialUpdate
    ) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        lesson = await self._repo.get_lesson(plan_id, lesson_id)
        if lesson is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Занятие не найдено",
            )
        fields = payload.model_fields_set
        if lesson.is_locked and ("hours" in fields or "lesson_kind" in fields):
            # Занятия аттестации: доступно только название темы.
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="В занятии аттестации часы и вид занятия изменять нельзя",
            )
        if "hours" in fields and payload.hours is not None:
            new_hours = payload.hours
            if new_hours != lesson.hours:
                await self._validate_hours(plan, lesson, new_hours)
                lesson.hours = new_hours
        if "theme_title" in fields and payload.theme_title is not None:
            lesson.theme_title = payload.theme_title
        kinds = self._kind_map(await self._get_settings_kinds())
        if "lesson_kind" in fields and payload.lesson_kind is not None:
            kind_locked_to_project = (
                lesson.source_theme_id is None
                and not lesson.is_locked
                and payload.lesson_kind != lesson.lesson_kind
            )
            if kind_locked_to_project:
                # Занятие курсового проектирования несёт часы КП — вид менять нельзя.
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Вид занятия курсового проектирования изменить нельзя",
                )
            if payload.lesson_kind in ("diff_credit", "credit") and not lesson.is_locked:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Вид занятия аттестации нельзя выбрать вручную",
                )
            kind = kinds.get(payload.lesson_kind)
            if kind is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Неизвестный вид занятия",
                )
            lesson.lesson_kind = payload.lesson_kind
            lesson.lesson_type = self._default_type_name(kind)
            lesson.goal_data = None
        if "lesson_type" in fields and payload.lesson_type is not None:
            kind = kinds.get(lesson.lesson_kind)
            allowed = [str(t.get("name", "")) for t in ((kind or {}).get("lesson_types") or [])]
            if payload.lesson_type not in allowed:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Неизвестный тип занятия для выбранного вида",
                )
            if payload.lesson_type != lesson.lesson_type:
                lesson.lesson_type = payload.lesson_type
                lesson.goal_data = None
        if "goal_data" in fields:
            lesson.goal_data = payload.goal_data
        if "homework" in fields:
            lesson.homework = payload.homework
        lesson.goal = self._goal_text(lesson, kinds.get(lesson.lesson_kind)) or None
        self._recompute_numbers(list(plan.lessons), kinds)
        await self._clear_generated_files(plan)
        await self._session.commit()
        return await self.get_detail(plan_id)

    async def _validate_hours(
        self, plan: CalendarPlan, lesson: CalendarPlanLesson, new_hours: int
    ) -> None:
        """Проверить, что часы занятия не выходят за рамки темы, раздела и семестра.

        При превышении ошибка содержит `allowed_hours` — максимально допустимое
        значение, чтобы клиент мог сам поправить введённое число.
        """
        if new_hours == lesson.hours:
            return
        kinds = self._kind_map(await self._get_settings_kinds())
        kind = kinds.get(lesson.lesson_kind)
        sources = [str(s) for s in ((kind or {}).get("hour_sources") or [])] or [lesson.lesson_kind]
        wp = await self._get_work_program(plan.work_program_id)

        allowed: int | None = None
        message: str | None = None

        def check(text: str, limit: int) -> None:
            nonlocal allowed, message
            if allowed is None or limit < allowed:
                allowed = limit
                message = text

        # 1) Ограничение по элементу темы РП (точный источник занятия).
        if lesson.source_entry_id is not None:
            entry_hours = self._entry_hours(wp, lesson.source_entry_id, lesson.lesson_kind)
            if entry_hours is not None:
                check(
                    "Часы занятия не могут превышать часы элемента темы "
                    f"в рабочей программе ({entry_hours} ч)",
                    entry_hours,
                )

        # 2) Ограничения по семестру (плановые часы РП по типам часов).
        sem = lesson.semester
        if sem is not None:
            plan_hours = self._plan_hours(wp, plan.semesters or [], kinds)
            used_hours = self._used_hours(plan, kinds)
            for source in sources:
                limit = plan_hours.get(source, {}).get(sem, 0)
                if limit <= 0:
                    continue
                used = used_hours.get(source, {}).get(sem, 0)
                max_hours = max(0, limit - used + lesson.hours)
                label = HOUR_SOURCE_RU.get(source, source)
                check(f"Превышены часы семестра: {label} (максимум {max_hours} ч)", max_hours)

        # 3) Ограничение по теме РП (часы тем по типам часов).
        if lesson.source_theme_id is not None:
            theme_limits = self._theme_hours_limits(wp, lesson.source_theme_id)
            for source in sources:
                theme_limit = theme_limits.get(source)
                if theme_limit is None:
                    continue
                used = self._used_hours_in_theme(plan, lesson, source, kinds)
                max_hours = max(0, theme_limit - used + lesson.hours)
                label = HOUR_SOURCE_RU.get(source, source)
                check(f"Превышены часы темы: {label} (максимум {max_hours} ч)", max_hours)

        if allowed is not None and new_hours > allowed:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "message": message or "Часы занятия превышают лимит",
                    "allowed_hours": allowed,
                },
            )

    def _entry_hours(self, wp: WorkProgram, entry_id: uuid.UUID, lesson_kind: str) -> int | None:
        for section in wp.sections:
            for theme in section.themes:
                for entry in theme.entries:
                    if entry.id == entry_id:
                        mapped = ENTRY_KIND_TO_LESSON_KIND.get(entry.kind, entry.kind)
                        if mapped == lesson_kind:
                            return entry.hours
                        return None
        return None

    def _theme_hours_limits(self, wp: WorkProgram, theme_id: uuid.UUID) -> dict[str, int]:
        """Доступные часы темы по типам часов (из данных РП)."""
        mapping = {
            "lecture_hours": "theory_hours",
            "practice_hours": "practice_hours",
            "self_study_hours": "self_study_hours",
        }
        for section in wp.sections:
            for theme in section.themes:
                if theme.id == theme_id:
                    limits: dict[str, int] = {}
                    for source, field in mapping.items():
                        value = getattr(theme, field, None)
                        if value:
                            limits[source] = int(value)
                    return limits
        return {}

    async def replace_lessons(
        self, plan_id: uuid.UUID, lessons: list[LessonWrite]
    ) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        kinds = self._kind_map(await self._get_settings_kinds())
        plan.lessons.clear()
        for idx, item in enumerate(lessons):
            lesson = CalendarPlanLesson(
                position=idx,
                lesson_number=idx + 1,
                theme_title=item.theme_title,
                hours=item.hours,
                lesson_kind=item.lesson_kind,
                lesson_type=item.lesson_type
                or self._default_type_name(kinds.get(item.lesson_kind)),
                goal=None,
                goal_data=item.goal_data,
                homework=item.homework,
                source_theme_id=item.source_theme_id,
                source_entry_id=item.source_entry_id,
                semester=plan.semesters[0] if plan.semesters else None,
            )
            plan.lessons.append(lesson)
        self._recompute_numbers(list(plan.lessons), kinds)
        await self._clear_generated_files(plan)
        await self._session.commit()
        return await self.get_detail(plan_id)

    async def delete(self, plan_id: uuid.UUID) -> None:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        await self._repo.delete(plan)
        await self._session.commit()

    # --------------------------------------------------------------- settings

    async def get_settings(self) -> CalendarPlanSettingsRead:
        kinds = await self._get_settings_kinds()
        settings = await self._repo.get_settings()
        return CalendarPlanSettingsRead(
            lesson_kinds=[LessonKindConfig.model_validate(k) for k in kinds],
            updated_at=settings.updated_at if settings else None,
        )

    async def update_settings(
        self, lesson_kinds: list[LessonKindConfig]
    ) -> CalendarPlanSettingsRead:
        normalized = _normalize_lesson_kinds([k.model_dump() for k in lesson_kinds])
        if not normalized:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Некорректные настройки видов занятий",
            )
        settings = await self._repo.save_settings(normalized)
        return CalendarPlanSettingsRead(
            lesson_kinds=[LessonKindConfig.model_validate(k) for k in settings.lesson_kinds],
            updated_at=settings.updated_at,
        )

    # --------------------------------------------------------------- generate

    @staticmethod
    def _academic_year(year_begin: int | None, course: int) -> str | None:
        """Учебный год курса: начало = год начала обучения + (курс − 1), конец = начало + 1."""
        if not year_begin:
            return None
        start = year_begin + course - 1
        return f"{start}/{start + 1}"

    @staticmethod
    def _generated_file_base_name(plan: CalendarPlan, academic_year: str | None) -> str:
        """Имя файлов КТП: «КТП <группа> <дисциплина> <учебный год>»."""
        parts = [plan.group_name, plan.discipline_name, academic_year]
        return " ".join(["КТП", *(str(part) for part in parts if part)])

    async def generate(self, plan_id: uuid.UUID) -> CalendarPlanRead:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        kinds = self._kind_map(await self._get_settings_kinds())
        template = await self._templates.get_by_code(KTP_BASE_CODE)
        if template is None or template.file_id is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Не загружен базовый шаблон КТП (загрузите его в разделе Шаблоны)",
            )
        await self._refresh_title_from_work_program(plan)

        wp = await self._get_work_program(plan.work_program_id)
        # Часы занятий должны совпадать с планом: иначе документ разойдётся с РП.
        attestation_plan, has_attestation = await self._attestation_plan(wp, plan.semesters or [])
        mismatches = self._hours_mismatches(plan, wp, kinds, attestation_plan, has_attestation)
        if mismatches:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Нельзя сформировать КТП, пока часы занятий не совпадут с планом: "
                + "; ".join(mismatches),
            )
        context = await self._build_docx_context(plan, wp, kinds)

        _, template_bytes = await self._files.read(template.file_id)
        rendered = self._renderer.render(context, template_bytes=template_bytes)

        base_name = self._generated_file_base_name(
            plan, self._academic_year(wp.year_begin, plan.course)
        )
        docx_name = f"{base_name}.docx"
        pdf_name = f"{base_name}.pdf"
        prepared = await self._converter.prepare(rendered, file_name=docx_name)
        docx_file = await self._files.save(prepared.docx, docx_name, DOCX_CONTENT_TYPE)
        try:
            pdf_file = await self._files.save(prepared.pdf, pdf_name, PDF_CONTENT_TYPE)
        except Exception:
            await self._files.discard(docx_file)
            await self._session.rollback()
            raise

        plan.docx_file_id = docx_file.id
        plan.pdf_file_id = pdf_file.id
        try:
            await self._session.commit()
        except Exception:
            await self._files.discard(docx_file)
            await self._files.discard(pdf_file)
            await self._session.rollback()
            raise
        refreshed = await self._repo.get_by_id(plan_id)
        assert refreshed is not None
        return self.to_read(refreshed)

    async def _build_docx_context(
        self, plan: CalendarPlan, wp: WorkProgram, kinds: dict[str, dict[str, Any]]
    ) -> dict[str, object]:
        lessons_rows: list[dict[str, object]] = []
        current_semester: int | None = None
        current_section: uuid.UUID | None = None
        current_theme: uuid.UUID | None = None

        section_by_theme: dict[uuid.UUID, tuple[str, int]] = {}
        section_numbers: dict[uuid.UUID, int] = {}
        theme_numbers: dict[uuid.UUID, str] = {}
        section_id_by_theme: dict[uuid.UUID, uuid.UUID] = {}
        for section_index, section in enumerate(_ordered_sections(wp), start=1):
            for theme_index, theme in enumerate(section.themes, start=1):
                section_by_theme[theme.id] = (section.title, section.semester)
                section_numbers[theme.id] = section_index
                theme_numbers[theme.id] = f"{section_index}.{theme_index}"
                section_id_by_theme[theme.id] = section.id

        sorted_lessons = sorted(plan.lessons, key=lambda x: x.position)
        semester_totals: dict[int, int] = defaultdict(int)
        for lesson in sorted_lessons:
            kind = kinds.get(lesson.lesson_kind)
            semester_totals[lesson.semester or 0] += lesson.hours

        cp_header_done = False
        for lesson in sorted_lessons:
            kind = kinds.get(lesson.lesson_kind)
            if lesson.semester != current_semester and lesson.semester is not None:
                current_semester = lesson.semester
                current_section = None
                current_theme = None
                cp_header_done = False
                lessons_rows.append(
                    {
                        "merge_columns": 7,
                        "bold_cells": [0],
                        "center_cells": [0],
                        "col1": f"Семестр {current_semester}",
                    }
                )
            if (
                not lesson.is_locked
                and lesson.source_theme_id is None
                and lesson.lesson_kind == "course_project"
                and not cp_header_done
            ):
                # Блок курсового проектирования: после всех разделов, перед
                # промежуточной аттестацией.
                cp_header_done = True
                lessons_rows.append(
                    {
                        "merge_columns": 7,
                        "bold_cells": [0],
                        "center_cells": [0],
                        "col1": "Курсовое проектирование",
                    }
                )
            if lesson.source_theme_id is not None:
                section_title, _sem = section_by_theme.get(lesson.source_theme_id, ("", None))
                section_id = section_id_by_theme.get(lesson.source_theme_id)
                wp_theme: WorkProgramTheme | None = next(
                    (
                        t
                        for s in _ordered_sections(wp)
                        for t in s.themes
                        if t.id == lesson.source_theme_id
                    ),
                    None,
                )
                if section_id is not None and section_id != current_section:
                    current_section = section_id
                    section_number = section_numbers.get(lesson.source_theme_id)
                    number_prefix = f"{section_number}. " if section_number is not None else ""
                    lessons_rows.append(
                        {
                            "merge_columns": 7,
                            "bold_cells": [0],
                            "center_cells": [0],
                            "col1": f"Раздел {number_prefix}{section_title}",
                        }
                    )
                if wp_theme is not None and wp_theme.id != current_theme:
                    current_theme = wp_theme.id
                    theme_number = theme_numbers.get(lesson.source_theme_id)
                    theme_prefix = f"{theme_number}. " if theme_number is not None else ""
                    lessons_rows.append(
                        {
                            "merge_columns": 7,
                            "bold_cells": [0],
                            "center_cells": [0],
                            "col1": f"Тема {theme_prefix}{wp_theme.title}",
                        }
                    )
            lessons_rows.append(
                {
                    "col1": str(lesson.lesson_number),
                    "col2": lesson.theme_title.strip(),
                    "col3": str(lesson.hours),
                    "col4": self._goal_text(lesson, kind),
                    "col5": self._resolved_type_name(lesson, kind),
                    "col6": self._kind_display_name(lesson, kind)
                    or (lesson.theme_title if lesson.is_locked else ""),
                    "col7": lesson.homework or "",
                }
            )
        # Итог по всем семестрам: одна строка, выравнивание по ширине.
        total_hours = sum(semester_totals.get(sem, 0) for sem in (plan.semesters or []))
        lessons_rows.append(
            {
                "merge_columns": 7,
                "bold_cells": [0],
                "justify_cells": [0],
                "col1": f"ИТОГО: {total_hours}",
            }
        )

        # Часы КТП: только выставленные — по видам часов (строки) и семестрам
        # (колонки) с итогом за год; подписи колонок содержат номер семестра
        # и сумму выставленных за него часов.
        semesters = plan.semesters or []
        used_hours = self._used_hours(plan, kinds)
        labels = self._hours_row_labels(wp)
        first_semester = semesters[0] if semesters else None
        second_semester = semesters[1] if len(semesters) > 1 else None

        def used_by_semester(source: str) -> dict[int, int]:
            if source == "attestation":
                locked: dict[int, int] = defaultdict(int)
                for lesson in sorted_lessons:
                    if (
                        lesson.is_locked
                        and lesson.lesson_kind in ATTESTATION_KIND_CODES
                        and lesson.semester is not None
                    ):
                        locked[lesson.semester] += lesson.hours
                return locked
            return {sem: used_hours.get(source, {}).get(sem, 0) for sem in semesters}

        def semester_header(semester: int | None) -> str:
            if semester is None:
                return ""
            return f"{semester} семестр - {semester_totals.get(semester, 0)}"

        hours_rows: list[dict[str, object]] = []
        for source in self._HOURS_ROW_ORDER:
            per_semester = used_by_semester(source)
            total_used = sum(per_semester.values())
            if total_used <= 0:
                continue
            hours_rows.append(
                {
                    "col1": labels.get(source, source),
                    "col2": per_semester.get(first_semester, 0) if first_semester else "",
                    "col3": per_semester.get(second_semester, 0) if second_semester else "",
                    "col4": total_used,
                }
            )
        # Аттестация, не учитываемая в КТП (экзамен, «Другое») — как консультации:
        # отдельные строки, часы показываются целиком.
        for label, per_semester in await self._display_attestation_hours(wp, semesters):
            total = sum(per_semester.values())
            if total <= 0:
                continue
            hours_rows.append(
                {
                    "col1": label,
                    "col2": per_semester.get(first_semester, 0) if first_semester else "",
                    "col3": per_semester.get(second_semester, 0) if second_semester else "",
                    "col4": total,
                }
            )

        author = plan.created_by
        cmk = author.cmk if author is not None else None
        cmk_chair = cmk.chair if cmk is not None else None
        college_profile = await CollegeProfileRepository(self._session).get_singleton()
        deputy_position = await PositionRepository(self._session).get_by_code(
            DEPUTY_UR_POSITION_CODE
        )
        year_total = sum(semester_totals.get(sem, 0) for sem in semesters)
        program_kind = _plan_kind_context(wp.plan.document_type, wp.plan.program_kind)
        return {
            "college": {
                "ministry_name": college_profile.ministry_name if college_profile else None,
                "organization_name": (
                    college_profile.organization_name if college_profile else None
                ),
                "organization_short_name": (
                    college_profile.organization_short_name if college_profile else None
                ),
            },
            "title": {
                "academic_year": self._academic_year(wp.year_begin, plan.course)
                or plan.academic_year
                or "",
                "discipline_code": plan.discipline_code or "",
                "discipline_name": plan.discipline_name or "",
                "specialty_code": plan.specialty_code or "",
                "specialty_name": plan.specialty_name or "",
                "group_name": plan.group_name or "",
                "course": plan.course,
                "semesters_text": ", ".join(str(s) for s in (plan.semesters or [])),
                "teacher_name": plan.teacher_name or "",
                "deputy_director_name": plan.deputy_director_name or "",
                "cmk_chair_name": plan.cmk_chair_name or "",
            },
            "positions": {
                "deputy_ur": {
                    "name": deputy_position.name if deputy_position else None,
                    "full_name": plan.deputy_director_name or None,
                },
            },
            "user": {
                "full_name": author.full_name if author is not None else "",
                "cmk": {
                    "code": cmk.code if cmk is not None else None,
                    "name": cmk.name if cmk is not None else None,
                    "chair": {"full_name": cmk_chair.doc_name if cmk_chair is not None else None},
                },
            },
            "plan": {
                "spec_code": plan.specialty_code or "",
                "spec_name": plan.specialty_name or "",
                "year_begin": wp.year_begin,
                "program_type_nominative": program_kind["program_type_nominative"],
            },
            "discipline": {
                "index": plan.discipline_code or "",
                "name": plan.discipline_name or "",
            },
            "hours_rows": hours_rows,
            "sem1_header": semester_header(first_semester),
            "sem2_header": semester_header(second_semester),
            "year_header": f"Год - {year_total}",
            "lesson_rows": lessons_rows,
            "lessons": [
                {
                    "number": lesson.lesson_number,
                    "theme_title": lesson.theme_title.strip(),
                    "hours": lesson.hours,
                    "goal": self._goal_text(lesson, kinds.get(lesson.lesson_kind)),
                    "lesson_type": lesson.lesson_type,
                    "lesson_kind": lesson.lesson_kind,
                    "homework": lesson.homework or "",
                }
                for lesson in sorted_lessons
            ],
            "meta": {},
        }

    async def get_file(self, plan_id: uuid.UUID, kind: str) -> tuple[StoredFile, bytes]:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        file_id = plan.docx_file_id if kind == "docx" else plan.pdf_file_id
        if file_id is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Файл КТП не сформирован",
            )
        return await self._files.read(file_id)
