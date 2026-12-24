"""Сервис календарно-тематических планов (КТП)."""

from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.calendar_plan_defaults import DEFAULT_LESSON_KINDS, ENTRY_KIND_TO_LESSON_KIND
from app.core.document_templates import KTP_BASE_CODE
from app.core.docx_renderer import DocxTemplateRenderer
from app.models.calendar_plan import CalendarPlan, CalendarPlanLesson
from app.models.cmk import Cmk
from app.models.discipline import Discipline, DisciplineSemester
from app.models.stored_file import StoredFile
from app.models.user import User
from app.models.work_program import (
    WorkProgram,
    WorkProgramSection,
    WorkProgramTheme,
)
from app.repositories.calendar_plan import CalendarPlanRepository
from app.repositories.document_template import DocumentTemplateRepository
from app.repositories.position import PositionRepository
from app.repositories.user import UserRepository
from app.schemas.calendar_plan import (
    CalendarPlanDetail,
    CalendarPlanList,
    CalendarPlanRead,
    CalendarPlanSettingsRead,
    CalendarPlanUpdate,
    LessonKindConfig,
    LessonPartialUpdate,
    LessonRead,
    LessonWrite,
    SemesterHoursRow,
)
from app.services.pdf_converter import PdfConverter
from app.services.stored_file import StoredFileService
from app.services.work_program import _ordered_entries, _ordered_sections, _ordered_themes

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
                "lesson_type": str(item.get("lesson_type", "")).strip(),
                "hour_sources": [
                    str(x).strip() for x in (item.get("hour_sources") or []) if str(x).strip()
                ],
                "numbered": bool(item.get("numbered", False)),
                "number_prefix": str(item.get("number_prefix", "")).strip(),
                "goal_template": str(item.get("goal_template", "")),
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
        settings = await self._repo.get_settings()
        if settings is None or not settings.lesson_kinds:
            return _default_kinds()
        return _normalize_lesson_kinds(settings.lesson_kinds)

    def _kind_map(self, kinds: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        return {k["code"]: k for k in kinds if k.get("enabled", True)}

    def _goal_for(self, kind: dict[str, Any] | None, topic: str) -> str:
        if not kind:
            return ""
        template = str((kind or {}).get("goal_template") or "")
        if not template:
            return ""
        return template.replace("{{topic}}", topic).replace("{{fill}}", "___")

    def _display_theme_title(self, lesson: CalendarPlanLesson, kind: dict[str, Any] | None) -> str:
        title = lesson.theme_title.strip()
        if lesson.work_number is not None and kind:
            prefix = str(kind.get("number_prefix") or "")
            if prefix:
                title = f"{prefix}{lesson.work_number}. {title}"
        return title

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
        """Значения титульных полей, наследуемые от рабочей программы."""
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
                    lesson_type = str(kind.get("lesson_type", "")) if kind else ""
                    topic = (entry.title or theme.title or "").strip()
                    lessons.append(
                        CalendarPlanLesson(
                            position=position,
                            lesson_number=position + 1,
                            theme_title=topic,
                            hours=entry.hours,
                            lesson_type=lesson_type,
                            lesson_kind=kind_code,
                            goal=self._goal_for(kind, topic) or None,
                            homework=None,
                            source_theme_id=theme.id,
                            source_entry_id=entry.id,
                            semester=section.semester,
                            work_number=None,
                        )
                    )
                    position += 1
        self._recompute_numbers(lessons, kind_map)
        return lessons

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
            if kind and kind.get("numbered") and kind.get("number_prefix"):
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
                academic_year=f"{wp.year_begin}-{wp.year_begin + 1}" if wp.year_begin else None,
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
        # Разделы/темы РП для группировки занятий.
        section_by_theme: dict[uuid.UUID, tuple[str, str]] = {}
        wp = await self._get_work_program(plan.work_program_id)
        for section in _ordered_sections(wp):
            for theme in section.themes:
                section_by_theme[theme.id] = (section.title, theme.title)
        lessons: list[LessonRead] = []
        for lesson in sorted(plan.lessons, key=lambda x: x.position):
            kind = kinds.get(lesson.lesson_kind)
            section_title, theme_title = ("", "")
            if lesson.source_theme_id is not None:
                section_title, theme_title = section_by_theme.get(lesson.source_theme_id, ("", ""))
            lessons.append(
                LessonRead(
                    id=lesson.id,
                    position=lesson.position,
                    lesson_number=lesson.lesson_number,
                    # Чистое значение темы: display-префикс (номер ПР/ЛР) добавляется
                    # только при формировании документа.
                    theme_title=lesson.theme_title,
                    hours=lesson.hours,
                    lesson_type=lesson.lesson_type
                    or (str(kind.get("lesson_type", "")) if kind else ""),
                    lesson_kind=lesson.lesson_kind,
                    goal=lesson.goal,
                    homework=lesson.homework,
                    source_theme_id=lesson.source_theme_id,
                    source_entry_id=lesson.source_entry_id,
                    semester=lesson.semester,
                    work_number=lesson.work_number,
                    rp_section_title=section_title or None,
                    rp_theme_title=theme_title or None,
                )
            )
        semester_hours = await self._semester_hours_rows(plan)
        usage = self._hours_usage_rows(plan, kinds)
        base = self.to_read(plan)
        return CalendarPlanDetail(
            **base.model_dump(), lessons=lessons, semester_hours=semester_hours, hours_usage=usage
        )

    async def _refresh_title_from_work_program(self, plan: CalendarPlan) -> None:
        """Синхронизировать неизменённые пользователем поля с рабочей программой."""
        wp = await self._get_work_program(plan.work_program_id)
        rp = self._rp_title_values(wp)
        plan.discipline_code = rp["discipline_code"] or None
        plan.discipline_name = rp["discipline_name"]
        plan.specialty_code = rp["specialty_code"] or None
        plan.specialty_name = rp["specialty_name"] or None
        plan.specialty_title = rp["specialty_title"] or None
        plan.group_name = wp.group_name
        plan.academic_year = f"{wp.year_begin}-{wp.year_begin + 1}" if wp.year_begin else None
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

    async def _semester_hours_rows(self, plan: CalendarPlan) -> list[SemesterHoursRow]:
        wp = await self._get_work_program(plan.work_program_id)
        by_number = {s.number: s for s in wp.discipline.semesters}
        rows: list[SemesterHoursRow] = []
        for sem in plan.semesters or []:
            semester_data = by_number.get(sem)

            def _h(name: str, data: DisciplineSemester | None = semester_data) -> int:
                value = getattr(data, name, None) if data is not None else None
                return int(value) if value is not None else 0

            rows.append(
                SemesterHoursRow(
                    semester=sem,
                    lecture_hours=_h("lecture_hours"),
                    practice_hours=_h("practice_hours"),
                    lab_hours=_h("lab_hours"),
                    self_study_hours=_h("self_study_hours"),
                    consultation_hours=_h("consultation_hours"),
                    course_project_hours=_h("course_project_hours"),
                    individual_hours=_h("individual_hours"),
                    seminar_hours=_h("seminar_hours"),
                    total_hours=_h("total_hours")
                    or sum(
                        _h(name)
                        for name in (
                            "lecture_hours",
                            "practice_hours",
                            "lab_hours",
                            "self_study_hours",
                            "consultation_hours",
                            "course_project_hours",
                            "individual_hours",
                            "seminar_hours",
                        )
                    ),
                )
            )
        return rows

    def _hours_usage_rows(
        self, plan: CalendarPlan, kinds: dict[str, dict[str, Any]]
    ) -> list[SemesterHoursRow]:
        usage: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for lesson in plan.lessons:
            kind = kinds.get(lesson.lesson_kind)
            if not kind:
                continue
            sem = lesson.semester
            if sem is None:
                continue
            for source in kind.get("hour_sources") or []:
                usage[sem][source] += lesson.hours
        rows: list[SemesterHoursRow] = []
        for sem in plan.semesters or []:
            data = usage.get(sem, {})
            rows.append(
                SemesterHoursRow(
                    semester=sem,
                    lecture_hours=data.get("lecture_hours", 0),
                    practice_hours=data.get("practice_hours", 0),
                    lab_hours=data.get("lab_hours", 0),
                    self_study_hours=data.get("self_study_hours", 0),
                    consultation_hours=data.get("consultation_hours", 0),
                    course_project_hours=data.get("course_project_hours", 0),
                    individual_hours=data.get("individual_hours", 0),
                    seminar_hours=data.get("seminar_hours", 0),
                    total_hours=sum(data.values()),
                )
            )
        return rows

    async def update(self, plan_id: uuid.UUID, payload: CalendarPlanUpdate) -> CalendarPlanDetail:
        plan = await self._repo.get_by_id(plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="КТП не найден",
            )
        fields = payload.model_fields_set
        if "teacher_name" in fields:
            plan.teacher_name = payload.teacher_name
            plan.teacher_overridden = True
        if "deputy_director_name" in fields:
            plan.deputy_director_name = payload.deputy_director_name
            plan.deputy_overridden = True
        if "cmk_chair_name" in fields:
            plan.cmk_chair_name = payload.cmk_chair_name
            plan.cmk_overridden = True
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
        new_hours = lesson.hours
        if "hours" in fields and payload.hours is not None:
            new_hours = payload.hours
        if "hours" in fields and new_hours != lesson.hours:
            await self._validate_hours(plan, lesson, new_hours)
        if "theme_title" in fields and payload.theme_title is not None:
            lesson.theme_title = payload.theme_title
        if "hours" in fields and payload.hours is not None:
            lesson.hours = payload.hours
        if "lesson_kind" in fields and payload.lesson_kind is not None:
            kinds = self._kind_map(await self._get_settings_kinds())
            kind = kinds.get(payload.lesson_kind)
            if kind is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Неизвестный вид занятия",
                )
            lesson.lesson_kind = payload.lesson_kind
            lesson.lesson_type = str(kind.get("lesson_type", ""))
            if not lesson.goal and kind.get("goal_template"):
                lesson.goal = self._goal_for(kind, lesson.theme_title)
        if "goal" in fields:
            lesson.goal = payload.goal
        if "homework" in fields:
            lesson.homework = payload.homework
        self._recompute_numbers(
            list(plan.lessons), self._kind_map(await self._get_settings_kinds())
        )
        await self._session.commit()
        return await self.get_detail(plan_id)

    async def _validate_hours(
        self, plan: CalendarPlan, lesson: CalendarPlanLesson, new_hours: int
    ) -> None:
        """Проверить, что часы занятия не выходят за рамки темы, раздела и семестра."""
        if new_hours == lesson.hours:
            return
        kinds = self._kind_map(await self._get_settings_kinds())
        kind = kinds.get(lesson.lesson_kind)
        sources = [str(s) for s in ((kind or {}).get("hour_sources") or [])] or [lesson.lesson_kind]
        delta = new_hours - lesson.hours

        # 1) Ограничение по элементу темы РП (точный источник занятия).
        if lesson.source_entry_id is not None:
            wp = await self._get_work_program(plan.work_program_id)
            entry_hours = self._entry_hours(wp, lesson.source_entry_id, lesson.lesson_kind)
            if entry_hours is not None and new_hours > entry_hours:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        "Часы занятия не могут превышать часы элемента темы "
                        f"в рабочей программе ({entry_hours} ч)"
                    ),
                )

        # 2) Ограничения по семестру (часы дисциплины по типам часов).
        semester_hours = {row.semester: row for row in await self._semester_hours_rows(plan)}
        sem = lesson.semester
        if sem is not None:
            usage = self._hours_usage_rows(plan, kinds)
            usage_row = next((u for u in usage if u.semester == sem), None)
            limits = semester_hours.get(sem)
            if limits is not None:
                for source in sources:
                    used = getattr(usage_row, source, 0) if usage_row is not None else 0
                    limit = getattr(limits, source, 0)
                    if limit <= 0:
                        continue
                    if used + delta > limit:
                        label = HOUR_SOURCE_RU.get(source, source)
                        raise HTTPException(
                            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                            detail=(
                                f"Превышены часы семестра: {label} ({used + delta} из {limit} ч)"
                            ),
                        )

        # 3) Ограничение по теме РП (часы тем по типам часов).
        if lesson.source_theme_id is not None:
            wp = await self._get_work_program(plan.work_program_id)
            theme_limits = self._theme_hours_limits(wp, lesson.source_theme_id)
            for source in sources:
                limit = theme_limits.get(source)
                if limit is None:
                    continue
                used = self._used_hours_in_theme(plan, lesson, source, kinds)
                if used + delta > limit:
                    label = HOUR_SOURCE_RU.get(source, source)
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(f"Превышены часы темы: {label} ({used + delta} из {limit} ч)"),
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
                goal=item.goal,
                homework=item.homework,
                source_theme_id=item.source_theme_id,
                source_entry_id=item.source_entry_id,
                semester=plan.semesters[0] if plan.semesters else None,
            )
            plan.lessons.append(lesson)
        self._recompute_numbers(list(plan.lessons), kinds)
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
        context = self._build_docx_context(plan, wp, kinds)

        _, template_bytes = await self._files.read(template.file_id)
        rendered = self._renderer.render(context, template_bytes=template_bytes)

        base_name = f"КТП {plan.discipline_name} {plan.group_name or ''} {plan.course} курс".strip()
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

    def _build_docx_context(
        self, plan: CalendarPlan, wp: WorkProgram, kinds: dict[str, dict[str, Any]]
    ) -> dict[str, object]:
        lessons_rows: list[dict[str, object]] = []
        current_semester: int | None = None
        current_section: str | None = None
        current_theme: str | None = None

        section_by_theme: dict[uuid.UUID, tuple[str, int]] = {}
        for section in _ordered_sections(wp):
            for theme in section.themes:
                section_by_theme[theme.id] = (section.title, section.semester)

        sorted_lessons = sorted(plan.lessons, key=lambda x: x.position)
        semester_totals: dict[int, int] = defaultdict(int)
        for lesson in sorted_lessons:
            kind = kinds.get(lesson.lesson_kind)
            semester_totals[lesson.semester or 0] += lesson.hours

        for lesson in sorted_lessons:
            kind = kinds.get(lesson.lesson_kind)
            if lesson.semester != current_semester and lesson.semester is not None:
                current_semester = lesson.semester
                current_section = None
                current_theme = None
                lessons_rows.append(
                    {
                        "merge_columns": 7,
                        "bold_cells": [0],
                        "col1": f"СЕМЕСТР {current_semester}",
                    }
                )
            if lesson.source_theme_id is not None:
                section_title, _sem = section_by_theme.get(lesson.source_theme_id, ("", None))
                wp_theme: WorkProgramTheme | None = next(
                    (
                        t
                        for s in _ordered_sections(wp)
                        for t in s.themes
                        if t.id == lesson.source_theme_id
                    ),
                    None,
                )
                if section_title != current_section and section_title:
                    current_section = section_title
                    lessons_rows.append(
                        {
                            "merge_columns": 7,
                            "bold_cells": [0],
                            "col1": f"Раздел: {section_title}",
                        }
                    )
                if wp_theme is not None and wp_theme.title != current_theme:
                    current_theme = wp_theme.title
                    lessons_rows.append(
                        {
                            "merge_columns": 7,
                            "bold_cells": [0],
                            "col1": f"Тема: {theme.title}",
                        }
                    )
            lessons_rows.append(
                {
                    "col1": str(lesson.lesson_number),
                    "col2": self._display_theme_title(lesson, kind),
                    "col3": str(lesson.hours),
                    "col4": lesson.goal or "",
                    "col5": lesson.lesson_type
                    or (str(kind.get("lesson_type", "")) if kind else ""),
                    "col6": str(kind.get("name", lesson.lesson_kind))
                    if kind
                    else lesson.lesson_kind,
                    "col7": lesson.homework or "",
                }
            )
        for sem in plan.semesters or []:
            lessons_rows.append(
                {
                    "merge_columns": 7,
                    "bold_cells": [0],
                    "col1": f"ИТОГО за семестр {sem}: {semester_totals.get(sem, 0)} ч",
                }
            )

        semester_hours_rows = [row.model_dump() for row in self._hours_usage_rows(plan, kinds)]

        author = plan.created_by
        cmk_chair = author.cmk.chair if author is not None and author.cmk else None
        return {
            "college": {},
            "title": {
                "academic_year": plan.academic_year or "",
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
            "positions": {},
            "user": {"full_name": author.full_name if author is not None else ""},
            "cmk": {
                "name": author.cmk.name if author is not None and author.cmk else None,
                "chair": {"full_name": cmk_chair.doc_name if cmk_chair is not None else None},
            },
            "plan": {
                "spec_code": plan.specialty_code or "",
                "spec_name": plan.specialty_name or "",
            },
            "discipline": {
                "index": plan.discipline_code or "",
                "name": plan.discipline_name or "",
            },
            "semesters_hours": semester_hours_rows,
            "lesson_rows": lessons_rows,
            "lessons": [
                {
                    "number": lesson.lesson_number,
                    "theme_title": self._display_theme_title(lesson, kinds.get(lesson.lesson_kind)),
                    "hours": lesson.hours,
                    "goal": lesson.goal or "",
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
