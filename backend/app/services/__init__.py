"""Сервисы бизнес-логики."""

from app.services.auth import UserManager
from app.services.cmk import CmkService
from app.services.competency import CompetencyService
from app.services.department import DepartmentService
from app.services.discipline import (
    DisciplineCompetencyService,
    DisciplineControlService,
    DisciplineSemesterService,
    DisciplineService,
)
from app.services.educational_plan import EducationalPlanService
from app.services.plan_section import BaseSectionService, PlanSectionService
from app.services.position import PositionService
from app.services.practice import (
    PracticeCompetencyService,
    PracticeSemesterService,
    PracticeService,
)
from app.services.role import RoleService
from app.services.specialty_department import SpecialtyDepartmentService
from app.services.user import UserService

__all__ = [
    "BaseSectionService",
    "CmkService",
    "CompetencyService",
    "DepartmentService",
    "DisciplineCompetencyService",
    "DisciplineControlService",
    "DisciplineSemesterService",
    "DisciplineService",
    "EducationalPlanService",
    "PlanSectionService",
    "PositionService",
    "PracticeCompetencyService",
    "PracticeSemesterService",
    "PracticeService",
    "RoleService",
    "SpecialtyDepartmentService",
    "UserManager",
    "UserService",
]
