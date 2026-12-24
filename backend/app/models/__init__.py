"""SQLAlchemy-модели. Импортируются для регистрации в metadata."""

from app.models.ai_settings import AiSettings
from app.models.auditorium import Auditorium, AuditoriumGroup
from app.models.calendar_plan import CalendarPlan, CalendarPlanLesson, CalendarPlanSettings
from app.models.cmk import Cmk
from app.models.college_profile import CollegeProfile
from app.models.competency import Competency
from app.models.department import Department
from app.models.discipline import (
    Discipline,
    DisciplineCompetency,
    DisciplineControl,
    DisciplineSemester,
)
from app.models.document_template import DocumentTemplate, TemplateGroup
from app.models.educational_plan import EducationalPlan
from app.models.feedback import Feedback
from app.models.plan_section import BaseSection, PlanSection
from app.models.position import Position
from app.models.practice import Practice, PracticeCompetency, PracticeSemester
from app.models.publication import Publication
from app.models.role import Role
from app.models.sample_program_content import SampleProgramContent
from app.models.site_appearance import SiteAppearance
from app.models.specialty_department import SpecialtyDepartment
from app.models.stored_file import StoredFile
from app.models.user import User
from app.models.user_appearance import UserAppearance
from app.models.work_program import (
    SampleProgram,
    WorkProgram,
    WorkProgramAssessmentRow,
    WorkProgramCompetencyRow,
    WorkProgramEdition,
    WorkProgramSection,
    WorkProgramTheme,
    WorkProgramThemeEntry,
)
from app.models.work_program_settings import WorkProgramSettings

__all__ = [
    "AiSettings",
    "CalendarPlan",
    "CalendarPlanLesson",
    "CalendarPlanSettings",
    "Auditorium",
    "AuditoriumGroup",
    "BaseSection",
    "Cmk",
    "CollegeProfile",
    "Competency",
    "Department",
    "Discipline",
    "DisciplineCompetency",
    "DisciplineControl",
    "DisciplineSemester",
    "DocumentTemplate",
    "EducationalPlan",
    "Feedback",
    "PlanSection",
    "Position",
    "Practice",
    "PracticeCompetency",
    "PracticeSemester",
    "Publication",
    "Role",
    "SampleProgram",
    "SampleProgramContent",
    "SiteAppearance",
    "SpecialtyDepartment",
    "StoredFile",
    "TemplateGroup",
    "User",
    "UserAppearance",
    "WorkProgram",
    "WorkProgramAssessmentRow",
    "WorkProgramCompetencyRow",
    "WorkProgramEdition",
    "WorkProgramSection",
    "WorkProgramSettings",
    "WorkProgramTheme",
    "WorkProgramThemeEntry",
]
