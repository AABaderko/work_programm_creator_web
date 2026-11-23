from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from fastapi_users.authentication import AuthenticationBackend, BearerTransport, JWTStrategy

from app.core.config import get_settings

if TYPE_CHECKING:
    from app.models.user import User

settings = get_settings()

bearer_transport = BearerTransport(tokenUrl=f"{settings.api_v1_prefix}/auth/jwt/login")


def get_jwt_strategy() -> JWTStrategy[User, uuid.UUID]:
    """Фабрика strategies (создаётся на запрос)."""
    return JWTStrategy(
        secret=settings.secret_key,
        lifetime_seconds=settings.access_token_lifetime_seconds,
    )


auth_backend: AuthenticationBackend[User, uuid.UUID] = AuthenticationBackend(
    name="jwt",
    transport=bearer_transport,
    get_strategy=get_jwt_strategy,
)
