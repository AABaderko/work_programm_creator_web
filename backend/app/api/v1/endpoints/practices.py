"""Практики, их семестры и компетенции."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    PracticeCompetencyServiceDep,
    PracticeSemesterServiceDep,
    PracticeServiceDep,
    require_permission,
)
from app.core.permissions import Permission
from app.models.practice import Practice, PracticeCompetency, PracticeSemester
from app.schemas.practice import (
    PracticeCompetencyCreate,
    PracticeCompetencyList,
    PracticeCompetencyRead,
    PracticeCompetencyUpdate,
    PracticeCreate,
    PracticeList,
    PracticeRead,
    PracticeSemesterCreate,
    PracticeSemesterList,
    PracticeSemesterRead,
    PracticeSemesterUpdate,
    PracticeUpdate,
)

router = APIRouter(tags=["practices"])

_READ = [Depends(require_permission(Permission.PLANS_READ))]
_MANAGE = [Depends(require_permission(Permission.PLANS_MANAGE))]


@router.get("/practices", response_model=PracticeList, summary="Практики плана", dependencies=_READ)
async def list_practices(
    service: PracticeServiceDep,
    plan_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=500, ge=1, le=1000),
) -> PracticeList:
    items, total = await service.list_entities(plan_id, skip, limit)
    return PracticeList(items=[PracticeRead.model_validate(item) for item in items], total=total)


@router.post(
    "/practices",
    response_model=PracticeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать практику",
    dependencies=_MANAGE,
)
async def create_practice(payload: PracticeCreate, service: PracticeServiceDep) -> Practice:
    return await service.create_entity(payload)


@router.patch(
    "/practices/{practice_id}",
    response_model=PracticeRead,
    summary="Редактировать практику",
    dependencies=_MANAGE,
)
async def update_practice(
    practice_id: uuid.UUID, payload: PracticeUpdate, service: PracticeServiceDep
) -> Practice:
    return await service.update_entity(practice_id, payload)


@router.delete(
    "/practices/{practice_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить практику",
    dependencies=_MANAGE,
)
async def delete_practice(practice_id: uuid.UUID, service: PracticeServiceDep) -> None:
    await service.delete_entity(practice_id)


@router.get(
    "/practice-semesters",
    response_model=PracticeSemesterList,
    summary="Семестры практики",
    dependencies=_READ,
)
async def list_practice_semesters(
    service: PracticeSemesterServiceDep,
    practice_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> PracticeSemesterList:
    items, total = await service.list_entities(practice_id, skip, limit)
    return PracticeSemesterList(
        items=[PracticeSemesterRead.model_validate(item) for item in items], total=total
    )


@router.post(
    "/practice-semesters",
    response_model=PracticeSemesterRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать семестр практики",
    dependencies=_MANAGE,
)
async def create_practice_semester(
    payload: PracticeSemesterCreate, service: PracticeSemesterServiceDep
) -> PracticeSemester:
    return await service.create_entity(payload)


@router.patch(
    "/practice-semesters/{semester_id}",
    response_model=PracticeSemesterRead,
    summary="Редактировать семестр практики",
    dependencies=_MANAGE,
)
async def update_practice_semester(
    semester_id: uuid.UUID,
    payload: PracticeSemesterUpdate,
    service: PracticeSemesterServiceDep,
) -> PracticeSemester:
    return await service.update_entity(semester_id, payload)


@router.delete(
    "/practice-semesters/{semester_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить семестр практики",
    dependencies=_MANAGE,
)
async def delete_practice_semester(
    semester_id: uuid.UUID, service: PracticeSemesterServiceDep
) -> None:
    await service.delete_entity(semester_id)


@router.get(
    "/practice-competencies",
    response_model=PracticeCompetencyList,
    summary="Компетенции практики",
    dependencies=_READ,
)
async def list_practice_competencies(
    service: PracticeCompetencyServiceDep,
    practice_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=200, ge=1, le=500),
) -> PracticeCompetencyList:
    items, total = await service.list_entities(practice_id, skip, limit)
    return PracticeCompetencyList(
        items=[PracticeCompetencyRead.model_validate(item) for item in items], total=total
    )


@router.post(
    "/practice-competencies",
    response_model=PracticeCompetencyRead,
    status_code=status.HTTP_201_CREATED,
    summary="Добавить компетенцию практике",
    dependencies=_MANAGE,
)
async def create_practice_competency(
    payload: PracticeCompetencyCreate, service: PracticeCompetencyServiceDep
) -> PracticeCompetency:
    return await service.create_entity(payload)


@router.patch(
    "/practice-competencies/{link_id}",
    response_model=PracticeCompetencyRead,
    summary="Редактировать компетенцию практики",
    dependencies=_MANAGE,
)
async def update_practice_competency(
    link_id: uuid.UUID,
    payload: PracticeCompetencyUpdate,
    service: PracticeCompetencyServiceDep,
) -> PracticeCompetency:
    return await service.update_entity(link_id, payload)


@router.delete(
    "/practice-competencies/{link_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить компетенцию практики",
    dependencies=_MANAGE,
)
async def delete_practice_competency(
    link_id: uuid.UUID, service: PracticeCompetencyServiceDep
) -> None:
    await service.delete_entity(link_id)
