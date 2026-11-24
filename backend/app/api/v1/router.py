"""Сборка всех роутеров API v1."""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, cmks, departments, positions, roles, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
api_router.include_router(positions.router)
api_router.include_router(cmks.router)
api_router.include_router(departments.router)
