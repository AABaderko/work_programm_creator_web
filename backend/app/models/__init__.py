"""SQLAlchemy-модели. Импортируются для регистрации в metadata."""

from app.models.cmk import Cmk
from app.models.competency import Competency
from app.models.department import Department
from app.models.discipline import (
    Discipline,
    DisciplineCompetency,
    DisciplineControl,
    DisciplineSemester,
)
from app.models.educational_plan import EducationalPlan
from app.models.plan_section import BaseSection, PlanSection
from app.models.position import Position
from app.models.practice import Practice, PracticeCompetency, PracticeSemester
from app.models.role import Role
from app.models.specialty_department import SpecialtyDepartment
from app.models.user import User

__all__ = [
    "BaseSection",
    "Cmk",
    "Competency",
    "Department",
    "Discipline",
    "DisciplineCompetency",
    "DisciplineControl",
    "DisciplineSemester",
    "EducationalPlan",
    "PlanSection",
    "Position",
    "Practice",
    "PracticeCompetency",
    "PracticeSemester",
    "Role",
    "SpecialtyDepartment",
    "User",
]
