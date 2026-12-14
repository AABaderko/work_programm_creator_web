"""Управление учебными планами и импорт файлов .osf/.onf."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError, PlanUpdateConfirmationRequired, ValidationError
from app.core.plan_constants import DOCUMENT_TYPE_SPO
from app.models.auditorium import Auditorium, AuditoriumGroup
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
from app.models.stored_file import StoredFile
from app.repositories.educational_plan import EducationalPlanRepository
from app.repositories.specialty_department import SpecialtyDepartmentRepository
from app.schemas.educational_plan import EducationalPlanCreate, EducationalPlanUpdate
from app.schemas.plan_import import (
    AuditoriumImport,
    DisciplineImport,
    PracticeImport,
    SectionImport,
)
from app.services.plan_import import parse_plan
from app.services.stored_file import StoredFileService

ChildKey = tuple[str, str | int | None, str | int | None]


def _utc(value: date | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return datetime.combine(value, time.min, tzinfo=UTC)


def _child_key(index: str | None, name: str, section_number: int | None) -> ChildKey:
    """Ключ дисциплины или практики: индекс из файла либо название и раздел."""
    if index:
        return ("index", index, None)
    return ("name", name, section_number)


class EducationalPlanService:
    def __init__(self, session: AsyncSession, files: StoredFileService) -> None:
        self._session = session
        self._plans = EducationalPlanRepository(session)
        self._specialties = SpecialtyDepartmentRepository(session)
        self._files = files

    async def list_plans(
        self,
        search: str | None,
        group_name: str | None,
        year_begin: int | None,
        skip: int,
        limit: int,
    ) -> tuple[list[EducationalPlan], int]:
        items = await self._plans.list_plans(search, group_name, year_begin, skip, limit)
        total = await self._plans.count_plans(search, group_name, year_begin)
        return items, total

    async def list_years(self) -> list[int]:
        return await self._plans.list_years()

    async def get_plan(self, plan_id: uuid.UUID) -> EducationalPlan:
        plan = await self._plans.get_by_id(plan_id)
        if plan is None:
            raise NotFoundError("Учебный план не найден")
        return plan

    async def create_plan(self, payload: EducationalPlanCreate) -> EducationalPlan:
        data = payload.model_dump(exclude_unset=True)
        # Разделение СПО/НПО убрано: план всегда сохраняется как СПО.
        data["document_type"] = DOCUMENT_TYPE_SPO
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
        old_spec_code = plan.spec_code
        data = payload.model_dump(exclude_unset=True)
        # Даже если клиент прислал НПО, план остаётся СПО.
        data["document_type"] = DOCUMENT_TYPE_SPO
        for key, value in data.items():
            setattr(
                plan, key, _utc(value) if key.endswith("_date") or key == "changed_at" else value
            )
        await self._specialties.ensure_code(plan.spec_code)
        await self._session.flush()
        if plan.spec_code != old_spec_code and not await self._plans.exists_with_spec_code(
            old_spec_code
        ):
            await self._specialties.delete_by_code(old_spec_code)
        await self._session.commit()
        await self._session.refresh(plan)
        return plan

    async def delete_plan(self, plan_id: uuid.UUID) -> None:
        plan = await self.get_plan(plan_id)
        spec_code = plan.spec_code
        file_id = plan.file_id
        await self._session.delete(plan)
        await self._session.flush()
        if not await self._plans.exists_with_spec_code(spec_code):
            await self._specialties.delete_by_code(spec_code)
        await self._session.commit()
        await self._files.delete(file_id)

    async def get_plan_file(self, plan_id: uuid.UUID) -> tuple[StoredFile, bytes]:
        plan = await self.get_plan(plan_id)
        if plan.file_id is None:
            raise NotFoundError("Файл учебного плана не найден")
        return await self._files.read(plan.file_id)

    async def _load_plan_for_import(self, plan_id: uuid.UUID) -> EducationalPlan:
        result = await self._session.execute(
            select(EducationalPlan)
            .where(EducationalPlan.id == plan_id)
            .options(
                selectinload(EducationalPlan.sections),
                selectinload(EducationalPlan.competencies),
                selectinload(EducationalPlan.auditorium_groups),
                selectinload(EducationalPlan.auditoriums),
                selectinload(EducationalPlan.disciplines)
                .selectinload(Discipline.semesters)
                .selectinload(DisciplineSemester.controls),
                selectinload(EducationalPlan.disciplines).selectinload(Discipline.competencies),
                selectinload(EducationalPlan.practices).selectinload(Practice.semesters),
                selectinload(EducationalPlan.practices).selectinload(Practice.competencies),
            )
        )
        plan = result.scalar_one_or_none()
        if plan is None:
            raise NotFoundError("Учебный план не найден")
        return plan

    async def _upsert_sections(
        self, plan: EducationalPlan, items: list[SectionImport]
    ) -> dict[int, uuid.UUID]:
        existing = {section.number: section for section in plan.sections}
        result: dict[int, PlanSection] = {}
        for position, item in enumerate(items):
            section = existing.get(item.number)
            if section is None:
                section = PlanSection(plan_id=plan.id, number=item.number)
                plan.sections.append(section)
                self._session.add(section)
            section.position = position
            section.name = item.name
            section.code = item.code
            section.group_code = item.group_code
            result[item.number] = section
        await self._session.flush()
        return {number: section.id for number, section in result.items()}

    async def _competency_ids(self, plan: EducationalPlan) -> dict[int, uuid.UUID]:
        await self._session.flush()
        return {competency.code: competency.id for competency in plan.competencies}

    async def _upsert_discipline_children(
        self,
        discipline: Discipline,
        item: DisciplineImport,
        competency_ids: dict[int, uuid.UUID],
    ) -> None:
        existing_semesters = {semester.number: semester for semester in discipline.semesters}
        semester_pairs: list[tuple[DisciplineSemester, list[int]]] = []
        for semester_item in item.semesters:
            values = semester_item.model_dump(exclude={"controls"})
            semester = existing_semesters.get(semester_item.number)
            if semester is None:
                semester = DisciplineSemester(discipline_id=discipline.id, controls=[], **values)
                discipline.semesters.append(semester)
                self._session.add(semester)
            else:
                for field, value in values.items():
                    setattr(semester, field, value)
            semester_pairs.append((semester, semester_item.controls))
        await self._session.flush()

        known_controls = {
            (control.semester_id, control.control_type)
            for semester in discipline.semesters
            for control in semester.controls
        }
        for semester, control_types in semester_pairs:
            for control_type in control_types:
                key = (semester.id, control_type)
                if key in known_controls:
                    continue
                control = DisciplineControl(
                    discipline_id=discipline.id,
                    semester_id=semester.id,
                    control_type=control_type,
                )
                semester.controls.append(control)
                self._session.add(control)
                known_controls.add(key)

        known_links = {link.competency_id for link in discipline.competencies}
        for code in item.competency_codes:
            competency_id = competency_ids[code]
            if competency_id in known_links:
                continue
            link = DisciplineCompetency(discipline_id=discipline.id, competency_id=competency_id)
            discipline.competencies.append(link)
            self._session.add(link)
            known_links.add(competency_id)

    async def _upsert_practice_children(
        self,
        practice: Practice,
        item: PracticeImport,
        competency_ids: dict[int, uuid.UUID],
    ) -> None:
        existing_semesters = {semester.number: semester for semester in practice.semesters}
        for semester_item in item.semesters:
            values = semester_item.model_dump()
            semester = existing_semesters.get(semester_item.number)
            if semester is None:
                semester = PracticeSemester(practice_id=practice.id, **values)
                practice.semesters.append(semester)
                self._session.add(semester)
            else:
                for field, value in values.items():
                    setattr(semester, field, value)

        known_links = {link.competency_id for link in practice.competencies}
        for code in item.competency_codes:
            competency_id = competency_ids[code]
            if competency_id in known_links:
                continue
            link = PracticeCompetency(practice_id=practice.id, competency_id=competency_id)
            practice.competencies.append(link)
            self._session.add(link)
            known_links.add(competency_id)

    async def _upsert_auditoriums(
        self, plan: EducationalPlan, parsed_auditoriums: list[AuditoriumImport]
    ) -> None:
        """Обновить группы и аудитории плана по данным файла.

        Совпавшие строки (группа — по названию, аудитория — по номеру и
        названию) обновляются, недостающие создаются.
        """
        existing_groups = {group.name.casefold(): group for group in plan.auditorium_groups}
        existing_auditoriums = {
            (auditorium.num_order, auditorium.name.casefold()): auditorium
            for auditorium in plan.auditoriums
        }
        current_group: AuditoriumGroup | None = None
        for position, item in enumerate(parsed_auditoriums):
            if item.is_group:
                group = existing_groups.get(item.name.casefold())
                if group is None:
                    group = AuditoriumGroup(plan_id=plan.id, name=item.name, position=position)
                    plan.auditorium_groups.append(group)
                    self._session.add(group)
                    # Флаш сразу: id новой группы нужен для привязки аудиторий.
                    await self._session.flush()
                    existing_groups[item.name.casefold()] = group
                else:
                    group.position = position
                current_group = group
                continue
            group_id = current_group.id if current_group is not None else None
            num_order = item.num_order if item.num_order is not None else position + 1
            auditorium = existing_auditoriums.get((num_order, item.name.casefold()))
            if auditorium is None:
                auditorium = Auditorium(
                    plan_id=plan.id,
                    group_id=group_id,
                    num_order=num_order,
                    name=item.name,
                    position=position,
                )
                plan.auditoriums.append(auditorium)
                self._session.add(auditorium)
            else:
                auditorium.group_id = group_id
                auditorium.position = position

    async def import_file(
        self,
        file_name: str,
        content: bytes,
        group_name: str | None = None,
        confirm_update: bool = False,
        content_type: str | None = None,
    ) -> EducationalPlan:
        """Разобрать файл и обновить план целиком, добавив недостающие записи.

        Повторная загрузка с теми же метаданными требует подтверждения, но сохраняет
        ID плана и дочерних записей: совпавшие строки обновляются, новые создаются.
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
            "program_kind": parsed.program_kind,
            "ed_form": parsed.ed_form,
            "year_begin": parsed.year_begin,
            "fgos_number": parsed.fgos_number,
            "fgos_date": _utc(parsed.fgos_date),
            "ratif_number": parsed.ratif_number,
            "ratif_date": _utc(parsed.ratif_date),
            "ratif_name": parsed.ratif_name,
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
                "program_kind": parsed.program_kind,
                "ed_form": parsed.ed_form,
                "year_begin": parsed.year_begin,
                "fgos_number": parsed.fgos_number,
                "fgos_date": parsed.fgos_date,
                "ratif_number": parsed.ratif_number,
                "ratif_date": parsed.ratif_date,
                "ratif_name": parsed.ratif_name,
                "changed_at": datetime.now(UTC),
            }
        )
        plan_data = {
            key: _utc(value) if key.endswith("_date") or key == "changed_at" else value
            for key, value in payload.model_dump(exclude_unset=True).items()
        }
        stored_file = await self._files.save(content, parsed.file_name, content_type)
        previous_file_id = existing.file_id if existing is not None else None
        plan_data["file_id"] = stored_file.id

        plan = existing if existing is not None else EducationalPlan(**plan_data)
        if existing is None:
            self._session.add(plan)
        else:
            for field, value in plan_data.items():
                setattr(plan, field, value)
        await self._session.flush()
        # Загружаем все дочерние коллекции сразу: в async-сессии нельзя
        # обращаться к незагруженным связям через lazy loading.
        plan = await self._load_plan_for_import(plan.id)

        section_ids = await self._upsert_sections(plan, parsed.sections)

        existing_competencies = {item.code: item for item in plan.competencies}
        for competency_item in parsed.competencies:
            competency = existing_competencies.get(competency_item.code)
            if competency is None:
                competency = Competency(plan_id=plan.id, code=competency_item.code)
                plan.competencies.append(competency)
                self._session.add(competency)
            competency.index = competency_item.index
            competency.name = competency_item.name
        competency_ids = await self._competency_ids(plan)

        number_by_section_id = {section.id: section.number for section in plan.sections}
        existing_disciplines: dict[ChildKey, Discipline] = {}
        for existing_discipline in plan.disciplines:
            section_number = (
                number_by_section_id.get(existing_discipline.section_id)
                if existing_discipline.section_id is not None
                else None
            )
            key = _child_key(existing_discipline.index, existing_discipline.name, section_number)
            existing_disciplines[key] = existing_discipline

        discipline_pairs: list[tuple[Discipline, DisciplineImport]] = []
        for position, discipline_item in enumerate(parsed.disciplines):
            values = discipline_item.model_dump(
                exclude={"section_number", "semesters", "competency_codes"}
            )
            section_id = (
                section_ids.get(discipline_item.section_number)
                if discipline_item.section_number is not None
                else None
            )
            key = _child_key(
                discipline_item.index, discipline_item.name, discipline_item.section_number
            )
            discipline = existing_disciplines.get(key)
            if discipline is None:
                discipline = Discipline(
                    plan_id=plan.id,
                    position=position,
                    section_id=section_id,
                    semesters=[],
                    competencies=[],
                    **values,
                )
                plan.disciplines.append(discipline)
                self._session.add(discipline)
            else:
                discipline.position = position
                discipline.section_id = section_id
                for field, value in values.items():
                    setattr(discipline, field, value)
            discipline_pairs.append((discipline, discipline_item))
        await self._session.flush()

        for discipline, discipline_item in discipline_pairs:
            await self._upsert_discipline_children(discipline, discipline_item, competency_ids)

        number_by_section_id = {section.id: section.number for section in plan.sections}
        existing_practices: dict[ChildKey, Practice] = {}
        for existing_practice in plan.practices:
            section_number = (
                number_by_section_id.get(existing_practice.section_id)
                if existing_practice.section_id is not None
                else None
            )
            key = _child_key(existing_practice.index, existing_practice.name, section_number)
            existing_practices[key] = existing_practice

        for position, practice_item in enumerate(parsed.practices):
            values = practice_item.model_dump(
                exclude={"section_number", "semesters", "competency_codes"}
            )
            section_id = (
                section_ids.get(practice_item.section_number)
                if practice_item.section_number is not None
                else None
            )
            key = _child_key(practice_item.index, practice_item.name, practice_item.section_number)
            practice = existing_practices.get(key)
            if practice is None:
                practice = Practice(
                    plan_id=plan.id,
                    position=position,
                    section_id=section_id,
                    semesters=[],
                    competencies=[],
                    **values,
                )
                plan.practices.append(practice)
                self._session.add(practice)
            else:
                practice.position = position
                practice.section_id = section_id
                for field, value in values.items():
                    setattr(practice, field, value)
            await self._upsert_practice_children(practice, practice_item, competency_ids)

        await self._upsert_auditoriums(plan, parsed.auditoriums)

        try:
            await self._session.commit()
        except Exception:
            await self._session.rollback()
            await self._files.discard(stored_file)
            raise
        await self._session.refresh(plan)
        await self._files.delete(previous_file_id)
        return plan
