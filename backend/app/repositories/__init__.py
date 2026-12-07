"""Репозитории — только запросы к базе данных."""

from app.repositories.cmk import CmkRepository
from app.repositories.competency import CompetencyRepository
from app.repositories.department import DepartmentRepository
from app.repositories.educational_plan import EducationalPlanRepository
from app.repositories.plan_base import PlanEntityRepository
from app.repositories.plan_section import BaseSectionRepository, PlanSectionRepository
from app.repositories.position import PositionRepository
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository
from app.repositories.work_program import WorkProgramRepository

__all__ = [
    "BaseSectionRepository",
    "CmkRepository",
    "CompetencyRepository",
    "DepartmentRepository",
    "EducationalPlanRepository",
    "PlanEntityRepository",
    "PlanSectionRepository",
    "PositionRepository",
    "RoleRepository",
    "UserRepository",
    "WorkProgramRepository",
]
