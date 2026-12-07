"""Виды учебной работы и практическая подготовка."""

from __future__ import annotations

# Ключи строк таблицы часов. Используются и в настройках, и в редакторе.
# Порядок задаёт порядок строк в UI и в документах: теория, практика,
# лабораторные, курсовое проектирование, самостоятельная работа, аттестация.
HOUR_COMPONENT_CODES: tuple[str, ...] = (
    "theory",
    "practice",
    "lab",
    "course_project",
    "consultations",
    "self_study",
    "attestation",
)

HOUR_COMPONENT_LABELS: dict[str, str] = {
    "self_study": "Самостоятельная работа",
    "theory": "Теоретическое обучение",
    "practice": "Практические занятия",
    "lab": "Лабораторные работы",
    "course_project": "Курсовое проектирование",
    "consultations": "Консультации",
    "attestation": "Промежуточная аттестация",
}

# По умолчанию практическая подготовка включает практикумы, лабораторные,
# курсовое проектирование и самостоятельную работу.
DEFAULT_PRACTICAL_COMPONENTS: tuple[str, ...] = (
    "practice",
    "lab",
    "course_project",
    "self_study",
)
