"""Сервисы бизнес-логики."""

from app.services.auth import UserManager
from app.services.cmk import CmkService
from app.services.college_profile import CollegeProfileService
from app.services.competency import CompetencyService
from app.services.department import DepartmentService
from app.services.discipline import (
    DisciplineCompetencyService,
    DisciplineControlService,
    DisciplineSemesterService,
    DisciplineService,
)
from app.services.educational_plan import EducationalPlanService
from app.services.pdf_converter import LibreOfficePdfConverter, PdfConverter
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
from app.services.work_program import WorkProgramService

__all__ = [
    "BaseSectionService",
    "CmkService",
    "CollegeProfileService",
    "CompetencyService",
    "DepartmentService",
    "DisciplineCompetencyService",
    "DisciplineControlService",
    "DisciplineSemesterService",
    "DisciplineService",
    "EducationalPlanService",
    "LibreOfficePdfConverter",
    "PdfConverter",
    "PlanSectionService",
    "PositionService",
    "PracticeCompetencyService",
    "PracticeSemesterService",
    "PracticeService",
    "RoleService",
    "SpecialtyDepartmentService",
    "UserManager",
    "UserService",
    "WorkProgramService",
]
