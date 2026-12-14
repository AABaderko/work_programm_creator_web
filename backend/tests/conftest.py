"""Общие фикстуры: SQLite in-memory, сиды и HTTP-клиент."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from app.core.config import get_settings
from app.db.base import Base
from app.db.init_db import init_db
from app.db.session import get_async_session
from app.main import app
from app.models import Role, User  # noqa: F401  регистрация моделей
from app.storage import LocalFileStorage, get_file_storage
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

API_PREFIX = "/api/v1"

ADMIN_LOGIN = "admin"
ADMIN_PASSWORD = "admin12345"


@pytest_asyncio.fixture
async def session_maker(
    file_storage: LocalFileStorage,
) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as session:
        await init_db(session, get_settings(), file_storage)

    yield maker
    await engine.dispose()


@pytest.fixture
def file_storage(tmp_path: Path) -> LocalFileStorage:
    return LocalFileStorage(tmp_path / "files")


@pytest_asyncio.fixture
async def client(
    session_maker: async_sessionmaker[AsyncSession], file_storage: LocalFileStorage
) -> AsyncIterator[AsyncClient]:
    async def override_get_async_session() -> AsyncIterator[AsyncSession]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_async_session] = override_get_async_session
    app.dependency_overrides[get_file_storage] = lambda: file_storage

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as http_client:
        yield http_client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient) -> str:
    response = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": ADMIN_LOGIN, "password": ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text
    token: str = response.json()["access_token"]
    return token


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
