"""Нумерация видов занятий КТП: номер относится к виду занятия, а не к теме."""

import uuid

from app.models.calendar_plan import CalendarPlanLesson
from app.services.calendar_plan import CalendarPlanService


def _service() -> CalendarPlanService:
    """Чистые методы сервиса, зависимости не нужны."""
    return CalendarPlanService.__new__(CalendarPlanService)


def _lesson(lesson_kind: str, theme_title: str = "Тема занятия") -> CalendarPlanLesson:
    return CalendarPlanLesson(
        plan_id=uuid.uuid4(),
        position=0,
        lesson_number=1,
        theme_title=theme_title,
        hours=2,
        lesson_kind=lesson_kind,
    )


def _kinds() -> dict[str, dict[str, object]]:
    return {
        "practice": {"code": "practice", "name": "Практическая работа", "numbered": True},
        "lab": {"code": "lab", "name": "Лабораторная работа", "numbered": True},
        "lecture": {"code": "lecture", "name": "Лекция", "numbered": False},
    }


def test_numbered_kinds_get_separate_counters() -> None:
    service = _service()
    lessons = [
        _lesson("practice"),
        _lesson("lecture"),
        _lesson("lab"),
        _lesson("practice"),
    ]

    service._recompute_numbers(lessons, _kinds())

    assert [lesson.work_number for lesson in lessons] == [1, None, 1, 2]
    assert [lesson.lesson_number for lesson in lessons] == [1, 2, 3, 4]


def test_numbering_goes_to_kind_name_not_topic() -> None:
    service = _service()
    lesson = _lesson("practice", "Работа с массивами")
    service._recompute_numbers([lesson], _kinds())

    assert service._kind_display_name(lesson, _kinds()["practice"]) == "Практическая работа №1"
    # Тема остаётся без номера
    assert lesson.theme_title == "Работа с массивами"


def test_unnumbered_kind_name_has_no_number() -> None:
    service = _service()
    lesson = _lesson("lecture")

    assert service._kind_display_name(lesson, _kinds()["lecture"]) == "Лекция"


def test_unknown_kind_falls_back_to_code() -> None:
    service = _service()
    lesson = _lesson("custom_kind")

    assert service._kind_display_name(lesson, None) == "custom_kind"
