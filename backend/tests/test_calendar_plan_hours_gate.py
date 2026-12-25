"""Запрет генерации КТП, пока выставленные часы не совпадут с планом."""

import uuid

import pytest
from app.models.calendar_plan import CalendarPlan, CalendarPlanLesson
from app.models.discipline import Discipline, DisciplineSemester
from app.models.work_program import (
    WorkProgram,
    WorkProgramSection,
    WorkProgramTheme,
    WorkProgramThemeEntry,
)
from app.services.calendar_plan import CalendarPlanService
from fastapi import HTTPException


def _service() -> CalendarPlanService:
    """Чистые методы сервиса, зависимости не нужны."""
    return CalendarPlanService.__new__(CalendarPlanService)


def _kinds() -> dict[str, dict[str, object]]:
    return {
        "lecture": {
            "code": "lecture",
            "name": "Лекция",
            "numbered": False,
            "hour_sources": ["lecture_hours"],
        },
        "practice": {
            "code": "practice",
            "name": "Практическая работа",
            "numbered": True,
            "hour_sources": ["practice_hours"],
        },
        "credit": {
            "code": "credit",
            "name": "Дифференцированный зачет",
            "numbered": False,
            "hour_sources": [],
        },
    }


def _discipline() -> Discipline:
    semester = DisciplineSemester(number=1, consultation_hours=2, lecture_hours=10)
    discipline = Discipline(
        theory_hours=10,
        practice_hours=6,
        lab_hours=0,
        self_study_hours=4,
        consultation_hours=2,
        course_project_hours=0,
        attestation_hours=0,
    )
    discipline.semesters = [semester]
    return discipline


def _wp() -> WorkProgram:
    return WorkProgram(hours={"attestation_type": ""}, discipline=_discipline())


def _lesson(
    lesson_kind: str,
    hours: int,
    semester: int | None = 1,
    locked: bool = False,
    theme_id: uuid.UUID | None = None,
) -> CalendarPlanLesson:
    return CalendarPlanLesson(
        id=uuid.uuid4(),
        plan_id=uuid.uuid4(),
        position=0,
        lesson_number=1,
        theme_title="Тема занятия",
        hours=hours,
        lesson_kind=lesson_kind,
        semester=semester,
        is_locked=locked,
        source_theme_id=theme_id,
    )


def _plan(lessons: list[CalendarPlanLesson]) -> CalendarPlan:
    plan = CalendarPlan(
        work_program_id=uuid.uuid4(),
        course=1,
        semesters=[1],
        discipline_name="Дисциплина",
    )
    plan.lessons = lessons
    return plan


def _wp_with_plan_hours(entries: dict[str, int]) -> tuple[WorkProgram, uuid.UUID, uuid.UUID]:
    """РП с плановыми часами видов в одной теме; возвращает РП, id темы и раздела."""
    theme = WorkProgramTheme(
        id=uuid.uuid4(),
        semester=1,
        title="Тема",
        position=0,
        work_program_id=uuid.uuid4(),
        section_id=uuid.uuid4(),
    )
    theme.entries = [
        WorkProgramThemeEntry(kind=kind, hours=hours, position=index, theme_id=theme.id)
        for index, (kind, hours) in enumerate(entries.items())
    ]
    section = WorkProgramSection(id=theme.section_id, semester=1, position=0, title="Раздел")
    section.themes = [theme]
    wp = _wp()
    wp.sections = [section]
    return wp, theme.id, section.id


def test_mismatches_block_generation_when_used_less_than_plan() -> None:
    service = _service()
    wp, _theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})
    plan = _plan([_lesson("lecture", 8), _lesson("practice", 6)])

    mismatches = service._hours_mismatches(plan, wp, _kinds(), {}, False)

    assert len(mismatches) == 1
    assert "Занятия на уроках (семестр 1)" in mismatches[0]
    assert "10 ч" in mismatches[0] and "8 ч" in mismatches[0]


def test_balanced_hours_allow_generation() -> None:
    service = _service()
    wp, theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})
    plan = _plan(
        [_lesson("lecture", 10, theme_id=theme_id), _lesson("practice", 6, theme_id=theme_id)]
    )

    assert service._hours_mismatches(plan, wp, _kinds(), {}, False) == []

    status = service._theme_hours_status(plan, wp, _kinds())
    assert len(status) == 1
    assert status[0].theme_id == theme_id
    assert status[0].underfilled is False
    assert status[0].exceeded is False
    assert [(cell.source, cell.plan, cell.used) for cell in status[0].cells] == [
        ("lecture_hours", 10, 10),
        ("practice_hours", 6, 6),
    ]


def test_consultation_hours_are_not_checked() -> None:
    service = _service()
    wp, _theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})
    plan = _plan([_lesson("lecture", 10), _lesson("practice", 6)])

    # В учебном плане есть консультации (семестр 1, 2 ч), занятий за них нет.
    mismatches = service._hours_mismatches(plan, wp, _kinds(), {}, False)

    assert mismatches == []
    assert all("Консультации" not in message for message in mismatches)


def test_attestation_hours_must_match_locked_lessons() -> None:
    service = _service()
    wp, _theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})

    # Аттестация по плану 3 ч, занятие зафиксировано на 3 ч — совпадает.
    balanced = _plan(
        [
            _lesson("lecture", 10),
            _lesson("practice", 6),
            _lesson("credit", 3, locked=True),
        ]
    )
    assert service._hours_mismatches(balanced, wp, _kinds(), {1: 3}, True) == []

    # Аттестация по плану 3 ч, а занятие зафиксировано на 2 ч — расхождение.
    mismatched = _plan(
        [
            _lesson("lecture", 10),
            _lesson("practice", 6),
            _lesson("credit", 2, locked=True),
        ]
    )
    mismatches = service._hours_mismatches(mismatched, wp, _kinds(), {1: 3}, True)
    assert mismatches == ["Промежуточная аттестация (семестр 1): по плану 3 ч, выставлено 2 ч"]


def test_plan_hours_includes_course_project_from_semester() -> None:
    service = _service()
    wp, _theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})
    wp.discipline.course_project_hours = 14
    wp.discipline.semesters[0].course_project_hours = 14

    plan_hours = service._plan_hours(wp, [1], _kinds())

    assert plan_hours.get("course_project_hours", {}).get(1) == 14


def test_display_attestation_rows_shown_like_consultations() -> None:
    service = _service()
    wp, theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})
    plan = _plan(
        [_lesson("lecture", 10, theme_id=theme_id), _lesson("practice", 6, theme_id=theme_id)]
    )

    # Экзамен и «Другое» не учитываются в КТП, но показываются в таблице
    # часов отдельными строками целиком (split=False, без подсветки).
    display = [("Экзамен", {1: 2}), ("Другое", {1: 1})]
    rows = service._hours_table_rows(plan, wp, _kinds(), {}, False, display)

    exam = next(row for row in rows if row.label == "Экзамен")
    assert exam.split is False
    assert exam.exceeded is False and exam.underfilled is False
    assert exam.total_plan == 2 and exam.total_used == 0

    other = next(row for row in rows if row.label == "Другое")
    assert other.split is False and other.total_plan == 1

    # Они не влияют на сверку часов: без ошибок генерация разрешена.
    assert service._hours_mismatches(plan, wp, _kinds(), {}, False) == []


def test_hours_table_marks_underfilled_rows() -> None:
    service = _service()
    wp, _theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})
    underfilled = _plan([_lesson("lecture", 8), _lesson("practice", 6)])
    exceeded = _plan([_lesson("lecture", 12), _lesson("practice", 6)])

    rows = service._hours_table_rows(underfilled, wp, _kinds(), {}, False)
    by_source = {row.source: row for row in rows}

    assert by_source["lecture_hours"].underfilled is True
    assert by_source["lecture_hours"].exceeded is False
    assert by_source["practice_hours"].underfilled is False

    rows = service._hours_table_rows(exceeded, wp, _kinds(), {}, False)
    by_source = {row.source: row for row in rows}

    assert by_source["lecture_hours"].exceeded is True
    assert by_source["lecture_hours"].underfilled is False


def test_theme_hours_status_marks_underfilled_and_exceeded() -> None:
    service = _service()
    wp, theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})

    # Недобор по лекциям: план 10, выставлено 8 (практики сбалансированы).
    underfilled = _plan(
        [_lesson("lecture", 8, theme_id=theme_id), _lesson("practice", 6, theme_id=theme_id)]
    )
    status = service._theme_hours_status(underfilled, wp, _kinds())
    assert len(status) == 1
    assert status[0].underfilled is True
    assert status[0].exceeded is False

    # Перебор по лекциям при недоборе по практикам: итог не маскирует виды.
    mixed = _plan(
        [_lesson("lecture", 12, theme_id=theme_id), _lesson("practice", 2, theme_id=theme_id)]
    )
    status = service._theme_hours_status(mixed, wp, _kinds())
    assert len(status) == 1
    assert status[0].theme_id == theme_id
    assert status[0].exceeded is True
    assert status[0].underfilled is True
    cells = {cell.source: cell for cell in status[0].cells}
    assert (cells["lecture_hours"].plan, cells["lecture_hours"].used) == (10, 12)
    assert (cells["practice_hours"].plan, cells["practice_hours"].used) == (6, 2)

    # Тема без занятий — недобор по всем видам (план 10 и 6, выставлено 0).
    empty = _plan([])
    status = service._theme_hours_status(empty, wp, _kinds())
    assert len(status) == 1
    assert status[0].underfilled is True
    assert status[0].exceeded is False
    assert all(cell.used == 0 for cell in status[0].cells)


def test_section_hours_status_sums_its_themes() -> None:
    service = _service()
    wp, theme_id, section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})

    # Раздел = сумма его тем: недобор по лекциям виден и на разделе.
    underfilled = _plan(
        [_lesson("lecture", 8, theme_id=theme_id), _lesson("practice", 6, theme_id=theme_id)]
    )
    status = service._section_hours_status(underfilled, wp, _kinds())
    assert len(status) == 1
    assert status[0].section_id == section_id
    assert status[0].underfilled is True
    assert status[0].exceeded is False
    assert [(cell.source, cell.plan, cell.used) for cell in status[0].cells] == [
        ("lecture_hours", 10, 8),
        ("practice_hours", 6, 6),
    ]

    # Сбалансированный раздел — без флагов.
    balanced = _plan(
        [_lesson("lecture", 10, theme_id=theme_id), _lesson("practice", 6, theme_id=theme_id)]
    )
    status = service._section_hours_status(balanced, wp, _kinds())
    assert len(status) == 1
    assert status[0].underfilled is False
    assert status[0].exceeded is False

    # Раздел без занятий — недобор по всем видам.
    status = service._section_hours_status(_plan([]), wp, _kinds())
    assert len(status) == 1
    assert status[0].section_id == section_id
    assert status[0].underfilled is True
    assert status[0].exceeded is False


async def test_validate_hours_error_contains_allowed_hours() -> None:
    service = _service()
    wp, theme_id, _section_id = _wp_with_plan_hours({"lecture": 10, "practice": 6})
    # Лимит темы по лекциям задаётся полем темы РП.
    wp.sections[0].themes[0].theory_hours = 10

    async def kinds_stub() -> list[dict[str, object]]:
        return list(_kinds().values())

    async def wp_stub(_plan_id: uuid.UUID) -> WorkProgram:
        return wp

    service._get_settings_kinds = kinds_stub  # type: ignore[method-assign]  # заглушка БД в юнит-тесте
    service._get_work_program = wp_stub  # type: ignore[method-assign]  # заглушка БД в юнит-тесте

    lesson = _lesson("lecture", 2, theme_id=theme_id)
    plan = _plan([lesson])

    # Пользователь ввёл 12 ч при лимите 10: ошибка несёт допустимый максимум.
    with pytest.raises(HTTPException) as exc_info:
        await service._validate_hours(plan, lesson, 12)

    detail = exc_info.value.detail
    assert isinstance(detail, dict)
    assert detail["allowed_hours"] == 10
    assert "максимум 10 ч" in detail["message"]

    # Допустимое значение проходит проверку без ошибки.
    await service._validate_hours(plan, lesson, 10)
