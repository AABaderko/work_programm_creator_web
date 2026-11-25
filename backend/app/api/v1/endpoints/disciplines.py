"""Дисциплины, семестры, аттестации и компетенции дисциплин."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    DisciplineCompetencyServiceDep,
    DisciplineControlServiceDep,
    DisciplineSemesterServiceDep,
    DisciplineServiceDep,
    require_permission,
)
from app.core.permissions import Permission
from app.models.discipline import (
    Discipline,
    DisciplineCompetency,
    DisciplineControl,
    DisciplineSemester,
)
from app.schemas.discipline import (
    DisciplineCompetencyCreate,
    DisciplineCompetencyList,
    DisciplineCompetencyRead,
    DisciplineCompetencyUpdate,
    DisciplineControlCreate,
    DisciplineControlList,
    DisciplineControlRead,
    DisciplineControlUpdate,
    DisciplineCreate,
    DisciplineList,
    DisciplineRead,
    DisciplineSemesterCreate,
    DisciplineSemesterList,
    DisciplineSemesterRead,
    DisciplineSemesterUpdate,
    DisciplineUpdate,
)

router = APIRouter(tags=["disciplines"])

_READ = [Depends(require_permission(Permission.PLANS_READ))]
_MANAGE = [Depends(require_permission(Permission.PLANS_MANAGE))]


@router.get(
    "/disciplines", response_model=DisciplineList, summary="Дисциплины плана", dependencies=_READ
)
async def list_disciplines(
    service: DisciplineServiceDep,
    plan_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
) -> DisciplineList:
    items, total = await service.list_entities(plan_id, skip, limit)
    return DisciplineList(
        items=[DisciplineRead.model_validate(item) for item in items], total=total
    )


@router.post(
    "/disciplines",
    response_model=DisciplineRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать дисциплину",
    dependencies=_MANAGE,
)
async def create_discipline(payload: DisciplineCreate, service: DisciplineServiceDep) -> Discipline:
    return await service.create_entity(payload)


@router.patch(
    "/disciplines/{discipline_id}",
    response_model=DisciplineRead,
    summary="Редактировать дисциплину",
    dependencies=_MANAGE,
)
async def update_discipline(
    discipline_id: uuid.UUID, payload: DisciplineUpdate, service: DisciplineServiceDep
) -> Discipline:
    return await service.update_entity(discipline_id, payload)


@router.delete(
    "/disciplines/{discipline_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить дисциплину",
    dependencies=_MANAGE,
)
async def delete_discipline(discipline_id: uuid.UUID, service: DisciplineServiceDep) -> None:
    await service.delete_entity(discipline_id)


@router.get(
    "/discipline-semesters",
    response_model=DisciplineSemesterList,
    summary="Семестры дисциплины",
    dependencies=_READ,
)
async def list_discipline_semesters(
    service: DisciplineSemesterServiceDep,
    discipline_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> DisciplineSemesterList:
    items, total = await service.list_entities(discipline_id, skip, limit)
    return DisciplineSemesterList(
        items=[DisciplineSemesterRead.model_validate(item) for item in items], total=total
    )


@router.post(
    "/discipline-semesters",
    response_model=DisciplineSemesterRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать семестр дисциплины",
    dependencies=_MANAGE,
)
async def create_discipline_semester(
    payload: DisciplineSemesterCreate, service: DisciplineSemesterServiceDep
) -> DisciplineSemester:
    return await service.create_entity(payload)


@router.patch(
    "/discipline-semesters/{semester_id}",
    response_model=DisciplineSemesterRead,
    summary="Редактировать семестр дисциплины",
    dependencies=_MANAGE,
)
async def update_discipline_semester(
    semester_id: uuid.UUID,
    payload: DisciplineSemesterUpdate,
    service: DisciplineSemesterServiceDep,
) -> DisciplineSemester:
    return await service.update_entity(semester_id, payload)


@router.delete(
    "/discipline-semesters/{semester_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить семестр дисциплины",
    dependencies=_MANAGE,
)
async def delete_discipline_semester(
    semester_id: uuid.UUID, service: DisciplineSemesterServiceDep
) -> None:
    await service.delete_entity(semester_id)


@router.get(
    "/discipline-controls",
    response_model=DisciplineControlList,
    summary="Аттестации дисциплины",
    dependencies=_READ,
)
async def list_discipline_controls(
    service: DisciplineControlServiceDep,
    discipline_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> DisciplineControlList:
    items, total = await service.list_entities(discipline_id, skip, limit)
    return DisciplineControlList(
        items=[DisciplineControlRead.model_validate(item) for item in items], total=total
    )


@router.post(
    "/discipline-controls",
    response_model=DisciplineControlRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать аттестацию дисциплины",
    dependencies=_MANAGE,
)
async def create_discipline_control(
    payload: DisciplineControlCreate, service: DisciplineControlServiceDep
) -> DisciplineControl:
    return await service.create_entity(payload)


@router.patch(
    "/discipline-controls/{control_id}",
    response_model=DisciplineControlRead,
    summary="Редактировать аттестацию дисциплины",
    dependencies=_MANAGE,
)
async def update_discipline_control(
    control_id: uuid.UUID,
    payload: DisciplineControlUpdate,
    service: DisciplineControlServiceDep,
) -> DisciplineControl:
    return await service.update_entity(control_id, payload)


@router.delete(
    "/discipline-controls/{control_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить аттестацию дисциплины",
    dependencies=_MANAGE,
)
async def delete_discipline_control(
    control_id: uuid.UUID, service: DisciplineControlServiceDep
) -> None:
    await service.delete_entity(control_id)


@router.get(
    "/discipline-competencies",
    response_model=DisciplineCompetencyList,
    summary="Компетенции дисциплины",
    dependencies=_READ,
)
async def list_discipline_competencies(
    service: DisciplineCompetencyServiceDep,
    discipline_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> DisciplineCompetencyList:
    items, total = await service.list_entities(discipline_id, skip, limit)
    return DisciplineCompetencyList(
        items=[DisciplineCompetencyRead.model_validate(item) for item in items], total=total
    )


@router.post(
    "/discipline-competencies",
    response_model=DisciplineCompetencyRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить компетенцию дисциплине",
    dependencies=_MANAGE,
)
async def create_discipline_competency(
    payload: DisciplineCompetencyCreate, service: DisciplineCompetencyServiceDep
) -> DisciplineCompetency:
    return await service.create_entity(payload)


@router.patch(
    "/discipline-competencies/{link_id}",
    response_model=DisciplineCompetencyRead,
    summary="Редактировать компетенцию дисциплины",
    dependencies=_MANAGE,
)
async def update_discipline_competency(
    link_id: uuid.UUID,
    payload: DisciplineCompetencyUpdate,
    service: DisciplineCompetencyServiceDep,
) -> DisciplineCompetency:
    return await service.update_entity(link_id, payload)


@router.delete(
    "/discipline-competencies/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить компетенцию дисциплины",
    dependencies=_MANAGE,
)
async def delete_discipline_competency(
    link_id: uuid.UUID, service: DisciplineCompetencyServiceDep
) -> None:
    await service.delete_entity(link_id)
