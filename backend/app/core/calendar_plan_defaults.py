"""Базовые виды занятий для календарно-тематических планов (КТП)."""

from __future__ import annotations

DEFAULT_LESSON_KINDS: list[dict[str, object]] = [
    {
        "code": "lecture",
        "name": "Лекция",
        "lesson_type": "Теоретическое занятие",
        "hour_sources": ["lecture_hours"],
        "numbered": False,
        "number_prefix": "",
        "goal_template": "Изучение темы: {{topic}}. {{fill}}",
        "enabled": True,
    },
    {
        "code": "practice",
        "name": "Практическая работа",
        "lesson_type": "Практическое занятие",
        "hour_sources": ["practice_hours"],
        "numbered": True,
        "number_prefix": "Практическая работа №",
        "goal_template": "Выполнение практического задания по теме: {{topic}}. {{fill}}",
        "enabled": True,
    },
    {
        "code": "lab",
        "name": "Лабораторная работа",
        "lesson_type": "Лабораторное занятие",
        "hour_sources": ["lab_hours"],
        "numbered": True,
        "number_prefix": "Лабораторная работа №",
        "goal_template": "Выполнение лабораторного задания по теме: {{topic}}. {{fill}}",
        "enabled": True,
    },
    {
        "code": "self_study",
        "name": "Самостоятельная работа",
        "lesson_type": "Самостоятельная работа",
        "hour_sources": ["self_study_hours"],
        "numbered": False,
        "number_prefix": "",
        "goal_template": "Самостоятельная работа/повторение материала по теме: {{topic}}. {{fill}}",
        "enabled": True,
    },
    {
        "code": "consultation",
        "name": "Консультация",
        "lesson_type": "Консультация",
        "hour_sources": ["consultation_hours"],
        "numbered": False,
        "number_prefix": "",
        "goal_template": "Организационная консультация по теме: {{topic}}. {{fill}}",
        "enabled": True,
    },
    {
        "code": "course_project",
        "name": "Курсовой проект",
        "lesson_type": "Занятие по курсовому проектированию",
        "hour_sources": ["course_project_hours"],
        "numbered": True,
        "number_prefix": "Курсовой проект №",
        "goal_template": "Выполнение этапа курсового проекта по теме: {{topic}}. {{fill}}",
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
