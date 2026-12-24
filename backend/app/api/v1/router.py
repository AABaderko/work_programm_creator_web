"""Сборка всех роутеров API v1."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    ai_settings,
    appearance,
    auditoriums,
    auth,
    calendar_plans,
    cmks,
    college,
    competencies,
    departments,
    disciplines,
    educational_plans,
    feedback,
    plan_sections,
    positions,
    practices,
    publications,
    roles,
    specialty_departments,
    templates,
    users,
    work_programs,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(appearance.router)
api_router.include_router(roles.router)
api_router.include_router(positions.router)
api_router.include_router(cmks.router)
api_router.include_router(departments.router)
api_router.include_router(college.router)
api_router.include_router(specialty_departments.router)
api_router.include_router(templates.router)
api_router.include_router(educational_plans.router)
api_router.include_router(plan_sections.base_router)
api_router.include_router(plan_sections.router)
api_router.include_router(competencies.router)
api_router.include_router(auditoriums.groups_router)
api_router.include_router(auditoriums.router)
api_router.include_router(disciplines.router)
api_router.include_router(practices.router)
api_router.include_router(publications.router)
api_router.include_router(feedback.router)
api_router.include_router(ai_settings.router)
api_router.include_router(calendar_plans.router)
api_router.include_router(work_programs.router)
