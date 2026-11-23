"""Сборка всех роутеров API v1."""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, roles, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(roles.router)
