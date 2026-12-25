"""Базовые виды занятий для календарно-тематических планов (КТП)."""

from __future__ import annotations

# Шаблон цели «Теоретическое занятие» (Лекция): «Сформировать/Изучить знания … и умения …».
# «Сформировать/Изучить» — выбор варианта (в тексте отображается только один),
# многоточия — места для заполнения пользователем.
LECTURE_GOAL_TEMPLATE: dict[str, object] = {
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

# Цель занятия по курсовому проектированию: свободный текст, заполняет преподаватель.
COURSE_PROJECT_GOAL_TEMPLATE: dict[str, object] = {
    "paragraphs": [[{"id": "goal_fill1", "type": "fill"}]]
}


def _type(name: str, goal_template: dict[str, object] | None = None) -> dict[str, object]:
    return {"name": name, "goal_template": goal_template}


DEFAULT_LESSON_KINDS: list[dict[str, object]] = [
    {
        "code": "lecture",
        "name": "Лекция",
        "hour_sources": ["lecture_hours"],
        "numbered": False,
        "lesson_types": [_type("Теоретическое занятие", LECTURE_GOAL_TEMPLATE)],
        "enabled": True,
    },
    {
        "code": "practice",
        "name": "Практическая работа",
        "hour_sources": ["practice_hours"],
        "numbered": True,
        "lesson_types": [_type("Практическое занятие")],
        "enabled": True,
    },
    {
        "code": "lab",
        "name": "Лабораторная работа",
        "hour_sources": ["lab_hours"],
        "numbered": True,
        "lesson_types": [_type("Лабораторное занятие")],
        "enabled": True,
    },
    {
        "code": "self_study",
        "name": "Самостоятельная работа",
        "hour_sources": ["self_study_hours"],
        "numbered": False,
        "lesson_types": [_type("Самостоятельная работа")],
        "enabled": True,
    },
    {
        "code": "consultation",
        "name": "Консультация",
        "hour_sources": ["consultation_hours"],
        "numbered": False,
        "lesson_types": [_type("Консультация")],
        "enabled": True,
    },
    {
        "code": "course_project",
        "name": "Курсовой проект",
        "hour_sources": ["course_project_hours"],
        "numbered": True,
        "lesson_types": [
            _type("Занятие по курсовому проектированию", COURSE_PROJECT_GOAL_TEMPLATE)
        ],
        "enabled": True,
    },
    {
        "code": "course_work",
        "name": "Курсовая работа",
        "hour_sources": ["course_project_hours"],
        "numbered": True,
        "lesson_types": [_type("Занятие по курсовой работе", COURSE_PROJECT_GOAL_TEMPLATE)],
        "enabled": True,
    },
    {
        "code": "diff_credit",
        "name": "Дифференцированный зачет",
        "hour_sources": [],
        "numbered": False,
        "lesson_types": [_type("Промежуточная аттестация")],
        "enabled": True,
    },
    {
        "code": "credit",
        "name": "Зачет",
        "hour_sources": [],
        "numbered": False,
        "lesson_types": [_type("Промежуточная аттестация")],
        "enabled": True,
    },
]

# Привязка kind видов занятий рабочей программы РП -> код вида занятия КТП (совпадают по имени).
ENTRY_KIND_TO_LESSON_KIND: dict[str, str] = {
    "lecture": "lecture",
    "practice": "practice",
    "lab": "lab",
    "self_study": "self_study",
    "consultation": "consultation",
    "course_project": "course_project",
}
