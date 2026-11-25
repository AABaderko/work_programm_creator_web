"""Управление учебными планами и импорт файлов .osf/.onf."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, PlanUpdateConfirmationRequired, ValidationError
from app.models.competency import Competency
from app.models.discipline import (
    Discipline,
    DisciplineCompetency,
    DisciplineControl,
    DisciplineSemester,
)
from app.models.educational_plan import EducationalPlan
from app.models.plan_section import PlanSection
from app.models.practice import Practice, PracticeCompetency, PracticeSemester
from app.repositories.educational_plan import EducationalPlanRepository
from app.repositories.specialty_department import SpecialtyDepartmentRepository
from app.schemas.educational_plan import EducationalPlanCreate, EducationalPlanUpdate
from app.schemas.plan_import import DisciplineImport, PracticeImport
from app.services.plan_import import parse_plan


def _utc(value: date | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return datetime.combine(value, time.min, tzinfo=UTC)


class EducationalPlanService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._plans = EducationalPlanRepository(session)
        self._specialties = SpecialtyDepartmentRepository(session)

    async def list_plans(
        self,
        search: str | None,
        group_name: str | None,
        skip: int,
        limit: int,
        include_archived: bool = False,
    ) -> tuple[list[EducationalPlan], int]:
        items = await self._plans.list_plans(search, group_name, skip, limit, include_archived)
        total = await self._plans.count_plans(search, group_name, include_archived)
        return items, total

    async def get_plan(self, plan_id: uuid.UUID) -> EducationalPlan:
        plan = await self._plans.get_by_id(plan_id)
        if plan is None:
            raise NotFoundError("Учебный план не найден")
        return plan

    async def create_plan(self, payload: EducationalPlanCreate) -> EducationalPlan:
        data = payload.model_dump(exclude_unset=True)
        for key in ("fgos_date", "ratif_date", "changed_at"):
            if data.get(key) is not None:
                data[key] = _utc(data[key])
        await self._specialties.ensure_code(payload.spec_code)
        plan = EducationalPlan(**data)
        self._session.add(plan)
        await self._session.commit()
        await self._session.refresh(plan)
        return plan

    async def update_plan(
        self, plan_id: uuid.UUID, payload: EducationalPlanUpdate
    ) -> EducationalPlan:
        plan = await self.get_plan(plan_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(
                plan, key, _utc(value) if key.endswith("_date") or key == "changed_at" else value
            )
        await self._session.commit()
        await self._session.refresh(plan)
        return plan

    async def delete_plan(self, plan_id: uuid.UUID) -> None:
        plan = await self.get_plan(plan_id)
        await self._session.delete(plan)
        await self._session.commit()

    async def import_file(
        self,
        file_name: str,
        content: bytes,
        group_name: str | None = None,
        file_changed_at: datetime | None = None,
        confirm_update: bool = False,
    ) -> EducationalPlan:
        """Разобрать файл и сохранить план со всеми связанными таблицами.

        Полное совпадение метаданных, включая год начала, архивирует текущую версию
        и создаёт новую — но только после подтверждения пользователем.
        """
        parsed = parse_plan(file_name, content)
        resolved_group = parsed.group_name or (group_name.strip() if group_name else None)
        if not resolved_group:
            raise ValidationError(
                "В названии файла не указана группа. Заполните поле «Группа» и повторите загрузку"
            )
        await self._specialties.ensure_code(parsed.spec_code)
        identity = {
            "group_name": resolved_group,
            "spec_code": parsed.spec_code,
            "spec_name": parsed.spec_name,
            "fgos_version": parsed.fgos_version,
            "document_type": parsed.document_type,
            "ed_form": parsed.ed_form,
            "year_begin": parsed.year_begin,
            "fgos_number": parsed.fgos_number,
            "fgos_date": _utc(parsed.fgos_date),
            "ratif_number": parsed.ratif_number,
            "ratif_date": _utc(parsed.ratif_date),
        }
        existing = await self._plans.find_duplicate(identity)
        if existing is not None and not confirm_update:
            raise PlanUpdateConfirmationRequired()

        payload = EducationalPlanCreate.model_validate(
            {
                "file_name": parsed.file_name,
                "group_name": resolved_group,
                "spec_code": parsed.spec_code,
                "spec_name": parsed.spec_name,
                "fgos_version": parsed.fgos_version,
                "document_type": parsed.document_type,
                "ed_form": parsed.ed_form,
                "year_begin": parsed.year_begin,
                "fgos_number": parsed.fgos_number,
                "fgos_date": parsed.fgos_date,
                "ratif_number": parsed.ratif_number,
                "ratif_date": parsed.ratif_date,
                "changed_at": parsed.changed_at or file_changed_at,
            }
        )
        plan_data = {
            key: _utc(value) if key.endswith("_date") or key == "changed_at" else value
            for key, value in payload.model_dump(exclude_unset=True).items()
        }
        if existing is not None:
            # Старая версия остаётся в базе со всеми связями: рабочие программы
            # ссылаются на её записи, поэтому удалять её нельзя.
            existing.is_active = False
        plan = EducationalPlan(**plan_data)
        self._session.add(plan)
        await self._session.flush()

        sections: list[PlanSection] = []
        for position, section_item in enumerate(parsed.sections):
            sections.append(
                PlanSection(
                    plan_id=plan.id,
                    number=section_item.number,
                    position=position,
                    name=section_item.name,
                    code=section_item.code,
                    group_code=section_item.group_code,
                )
            )
        self._session.add_all(sections)
        await self._session.flush()
        section_ids = {
            section_item.number: section.id
            for section_item, section in zip(parsed.sections, sections, strict=True)
        }

        competencies: list[Competency] = []
        for competency_item in parsed.competencies:
            competencies.append(
                Competency(
                    plan_id=plan.id,
                    code=competency_item.code,
                    index=competency_item.index,
                    name=competency_item.name,
                )
            )
        self._session.add_all(competencies)
        await self._session.flush()
        competency_ids = {
            competency_item.code: competency.id
            for competency_item, competency in zip(parsed.competencies, competencies, strict=True)
        }

        disciplines: list[tuple[Discipline, DisciplineImport]] = []
        for position, discipline_item in enumerate(parsed.disciplines):
            values = discipline_item.model_dump(
                exclude={"section_number", "semesters", "competency_codes"}
            )
            discipline = Discipline(
                plan_id=plan.id,
                position=position,
                section_id=(
                    section_ids.get(discipline_item.section_number)
                    if discipline_item.section_number is not None
                    else None
                ),
                **values,
            )
            disciplines.append((discipline, discipline_item))
        self._session.add_all([discipline for discipline, _ in disciplines])
        await self._session.flush()

        discipline_semesters: list[tuple[DisciplineSemester, list[int]]] = []
        for discipline, discipline_item in disciplines:
            for semester_item in discipline_item.semesters:
                values = semester_item.model_dump(exclude={"controls"})
                semester = DisciplineSemester(
                    discipline_id=discipline.id,
                    **values,
                )
                discipline_semesters.append((semester, semester_item.controls))
        self._session.add_all([semester for semester, _ in discipline_semesters])
        await self._session.flush()

        self._session.add_all(
            [
                DisciplineControl(
                    discipline_id=discipline.id,
                    semester_id=semester.id,
                    control_type=control_type,
                )
                for discipline, _ in disciplines
                for semester, controls in discipline_semesters
                if semester.discipline_id == discipline.id
                for control_type in controls
            ]
        )
        self._session.add_all(
            [
                DisciplineCompetency(
                    discipline_id=discipline.id, competency_id=competency_ids[code]
                )
                for discipline, discipline_item in disciplines
                for code in discipline_item.competency_codes
            ]
        )

        practices: list[tuple[Practice, PracticeImport]] = []
        for position, practice_item in enumerate(parsed.practices):
            values = practice_item.model_dump(
                exclude={"section_number", "semesters", "competency_codes"}
            )
            practice = Practice(
                plan_id=plan.id,
                position=position,
                section_id=(
                    section_ids.get(practice_item.section_number)
                    if practice_item.section_number is not None
                    else None
                ),
                **values,
            )
            practices.append((practice, practice_item))
        self._session.add_all([practice for practice, _ in practices])
        await self._session.flush()

        self._session.add_all(
            [
                PracticeSemester(
                    practice_id=practice.id,
                    number=practice_semester.number,
                    hours=practice_semester.hours,
                    weeks=practice_semester.weeks,
                    cwe=practice_semester.cwe,
                )
                for practice, practice_item in practices
                for practice_semester in practice_item.semesters
            ]
        )
        self._session.add_all(
            [
                PracticeCompetency(practice_id=practice.id, competency_id=competency_ids[code])
                for practice, practice_item in practices
                for code in practice_item.competency_codes
            ]
        )
        await self._session.commit()
        await self._session.refresh(plan)
        return plan
