"""Тесты аутентификации."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

ADMIN_LOGIN = "admin"
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "admin12345"


async def test_login_by_login_and_read_me(client: AsyncClient, admin_token: str) -> None:
    response = await client.get(f"{API_PREFIX}/users/me", headers=auth_headers(admin_token))

    assert response.status_code == 200
    body = response.json()
    assert body["login"] == ADMIN_LOGIN
    assert body["email"] == ADMIN_EMAIL
    assert body["role"]["code"] == "admin"
    assert "users:create" in body["role"]["permissions"]
    assert "hashed_password" not in body


async def test_login_wrong_password(client: AsyncClient) -> None:
    response = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": ADMIN_LOGIN, "password": "wrong-password"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "LOGIN_BAD_CREDENTIALS"


async def test_login_by_email_not_supported(client: AsyncClient) -> None:
    response = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": ADMIN_EMAIL, "password": ADMIN_PASSWORD},
    )

    assert response.status_code == 400


async def test_me_requires_token(client: AsyncClient) -> None:
    response = await client.get(f"{API_PREFIX}/users/me")

    assert response.status_code == 401


async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
