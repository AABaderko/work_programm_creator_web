"""Вход/выход через fastapi-users (логин и пароль)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import fastapi_users
from app.core.security import auth_backend

router = APIRouter(prefix="/auth/jwt", tags=["auth"])
router.include_router(fastapi_users.get_auth_router(auth_backend))
