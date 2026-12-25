"""Нумерация и шаблоны целей КТП: номер относится к виду занятия, цель — к шаблону."""

import uuid

from app.models.calendar_plan import CalendarPlan, CalendarPlanLesson
from app.services.calendar_plan import CalendarPlanService, _normalize_lesson_kinds

LECTURE_TEMPLATE: dict[str, object] = {
    "paragraphs": [
        [
            {"id": "goal_choice", "type": "choice", "options": ["Сформировать", "Изучить"]},
            {"id": "goal_txt1", "type": "text", "text": " знания "},
            {"id": "goal_fill1", "type": "fill"},
            {"id": "goal_txt2", "type": "text", "text": " и умения "},
            {"id": "goal_fill2", "type": "fill"},
        ]
    ]
}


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


def test_generated_file_name_group_discipline_year() -> None:
    service = _service()
    plan = CalendarPlan(
        work_program_id=uuid.uuid4(),
        course=1,
        semesters=[1, 2],
        discipline_name="Индивидуальное проектирование",
        group_name="756",
    )
    academic_year = "2026/2027"

    expected = "КТП 756 Индивидуальное проектирование 2026/2027"
    assert service._generated_file_base_name(plan, academic_year) == expected


def test_generated_file_name_skips_missing_parts() -> None:
    service = _service()
    plan = CalendarPlan(
        work_program_id=uuid.uuid4(),
        course=1,
        semesters=[1, 2],
        discipline_name="Дисциплина",
        group_name=None,
    )

    assert service._generated_file_base_name(plan, None) == "КТП Дисциплина"


def test_academic_year_depends_on_course() -> None:
    service = _service()

    # 2026 год начала обучения, 1 курс → «2026/2027».
    assert service._academic_year(2026, 1) == "2026/2027"
    # 2 курс → начало смещается на год обучения: «2027/2028».
    assert service._academic_year(2026, 2) == "2027/2028"
    assert service._academic_year(2026, 4) == "2029/2030"
    assert service._academic_year(None, 1) is None


# --------------------------------------------------------------------- цели


def _kind_with_types(*types: dict[str, object]) -> dict[str, object]:
    return {"code": "lecture", "name": "Лекция", "lesson_types": list(types)}


def test_compose_goal_uses_default_choice_and_fills() -> None:
    service = _service()
    kind = _kind_with_types({"name": "Теоретическое занятие", "goal_template": LECTURE_TEMPLATE})
    goal = service._compose_goal(
        kind,
        "Теоретическое занятие",
        {"fills": {"goal_fill1": "методы обучения", "goal_fill2": "планировать урок"}},
    )

    assert goal == "Сформировать знания методы обучения и умения планировать урок"


def test_compose_goal_user_choice_overrides_default() -> None:
    service = _service()
    kind = _kind_with_types({"name": "Теоретическое занятие", "goal_template": LECTURE_TEMPLATE})
    goal = service._compose_goal(
        kind,
        "Теоретическое занятие",
        {"choices": {"goal_choice": "Изучить"}, "fills": {"goal_fill1": "а", "goal_fill2": "б"}},
    )

    assert goal.startswith("Изучить знания а")


def test_compose_goal_empty_fills_collapse_whitespace() -> None:
    service = _service()
    kind = _kind_with_types({"name": "Теоретическое занятие", "goal_template": LECTURE_TEMPLATE})
    goal = service._compose_goal(kind, "Теоретическое занятие", None)

    assert goal == "Сформировать знания и умения"


def test_compose_goal_inserts_spaces_between_segments() -> None:
    service = _service()
    template: dict[str, object] = {
        "paragraphs": [
            [
                {"id": "c", "type": "choice", "options": ["Изучить"]},
                {"id": "t", "type": "text", "text": "тему"},
                {"id": "f", "type": "fill"},
            ]
        ]
    }
    kind = _kind_with_types({"name": "Тип", "goal_template": template})
    goal = service._compose_goal(kind, "Тип", {"fills": {"f": "массивов"}})

    assert goal == "Изучить тему массивов"


def test_compose_goal_each_type_has_own_template() -> None:
    service = _service()
    kind = _kind_with_types(
        {"name": "Теоретическое занятие", "goal_template": LECTURE_TEMPLATE},
        {"name": "Обзорное занятие", "goal_template": None},
    )

    with_template = service._compose_goal(kind, "Теоретическое занятие", None)
    without_template = service._compose_goal(kind, "Обзорное занятие", None)
    # Неизвестный тип -> первый тип вида
    fallback = service._compose_goal(kind, "Другой тип", None)

    assert with_template == "Сформировать знания и умения"
    assert without_template == ""
    assert fallback == "Сформировать знания и умения"


def test_compose_goal_multiple_paragraphs() -> None:
    service = _service()
    template: dict[str, object] = {
        "paragraphs": [
            [
                {"id": "c", "type": "choice", "options": ["Изучить"]},
                {"id": "t", "type": "text", "text": " тему "},
                {"id": "f", "type": "fill"},
            ],
            [{"id": "f2", "type": "fill"}],
        ]
    }
    kind = _kind_with_types({"name": "Тип", "goal_template": template})
    goal = service._compose_goal(
        kind,
        "Тип",
        {"fills": {"f": "работы с массивами", "f2": "Итоги"}},
    )

    assert goal == "Изучить тему работы с массивами\nИтоги"


def test_kind_without_template_goal_is_empty() -> None:
    service = _service()
    lesson = _lesson("practice")
    lesson.goal_data = {"fills": {"x": "y"}}
    kind = {"code": "practice", "lesson_types": [{"name": "Практическое занятие"}]}

    assert service._goal_text(lesson, kind) == ""


def test_legacy_settings_migrate_to_lesson_types() -> None:
    legacy_template = {
        "paragraphs": [[{"id": "f", "type": "fill"}]],
    }
    kinds = _normalize_lesson_kinds(
        [
            {
                "code": "lecture",
                "name": "Лекция",
                "lesson_type": "Теоретическое занятие",
                "goal_template": legacy_template,
            }
        ]
    )

    types = kinds[0]["lesson_types"]
    assert len(types) == 1
    assert types[0]["name"] == "Теоретическое занятие"
    migrated = types[0]["goal_template"]
    assert migrated is not None
    assert migrated["paragraphs"] == [[{"id": "f", "type": "fill", "text": "", "options": []}]]


def test_legacy_string_goal_template_is_dropped() -> None:
    kinds = _normalize_lesson_kinds(
        [
            {
                "code": "lecture",
                "name": "Лекция",
                "lesson_type": "Теоретическое занятие",
                "goal_template": "Изучение темы: {{topic}}. {{fill}}",
            }
        ]
    )

    types = kinds[0]["lesson_types"]
    assert types[0]["name"] == "Теоретическое занятие"
    assert types[0]["goal_template"] is None


def test_lesson_types_dedupe_and_require_one() -> None:
    kinds = _normalize_lesson_kinds(
        [
            {
                "code": "lecture",
                "name": "Лекция",
                "lesson_types": [
                    {"name": "Теоретическое занятие"},
                    {"name": "Теоретическое занятие"},
                    {"name": ""},
                ],
            }
        ]
    )
    assert len(kinds[0]["lesson_types"]) == 1
