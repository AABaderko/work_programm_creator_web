"""Тесты управления пользователями и правами доступа."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import ADMIN_LOGIN, ADMIN_PASSWORD, API_PREFIX, auth_headers

NEW_USER = {
    "login": "ivanov",
    "email": "ivanov@example.com",
    "last_name": "Иванов",
    "first_name": "Иван",
    "patronymic": "Иванович",
    "password": "secure-pass-123",
}


async def _user_payload(client: AsyncClient, token: str) -> dict:
    roles = await client.get(f"{API_PREFIX}/roles", headers=auth_headers(token))
    assert roles.status_code == 200
    manager_role = next(role for role in roles.json() if role["code"] == "manager")
    return {**NEW_USER, "role_id": manager_role["id"]}


async def test_create_update_delete_user(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    payload = await _user_payload(client, admin_token)

    created = await client.post(f"{API_PREFIX}/users", json=payload, headers=headers)
    assert created.status_code == 201, created.text
    user = created.json()
    assert user["login"] == NEW_USER["login"]
    assert user["role"]["code"] == "manager"
    assert "hashed_password" not in user
    user_id = user["id"]

    listed = await client.get(f"{API_PREFIX}/users", params={"search": "ivanov"}, headers=headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["id"] == user_id

    updated = await client.patch(
        f"{API_PREFIX}/users/{user_id}",
        json={"login": "ivanov-updated", "is_active": False},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["login"] == "ivanov-updated"
    assert updated.json()["is_active"] is False

    deleted = await client.delete(f"{API_PREFIX}/users/{user_id}", headers=headers)
    assert deleted.status_code == 204

    missing = await client.get(f"{API_PREFIX}/users/{user_id}", headers=headers)
    assert missing.status_code == 404


async def test_duplicate_login_returns_conflict(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    payload = await _user_payload(client, admin_token)

    first = await client.post(f"{API_PREFIX}/users", json=payload, headers=headers)
    assert first.status_code == 201

    duplicate = await client.post(f"{API_PREFIX}/users", json=payload, headers=headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Логин уже используется"


async def test_user_without_permission_cannot_list_users(
    client: AsyncClient, admin_token: str
) -> None:
    payload = await _user_payload(client, admin_token)
    created = await client.post(
        f"{API_PREFIX}/users",
        json=payload,
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 201

    login_response = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": NEW_USER["login"], "password": NEW_USER["password"]},
    )
    assert login_response.status_code == 200
    user_token = login_response.json()["access_token"]

    # У роли manager есть право users:read — запрос разрешён.
    allowed = await client.get(f"{API_PREFIX}/users", headers=auth_headers(user_token))
    assert allowed.status_code == 200

    # Права users:create у manager нет.
    denied = await client.post(
        f"{API_PREFIX}/users",
        json={**payload, "login": "another", "email": "another@example.com"},
        headers=auth_headers(user_token),
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Требуется право: users:create"


async def test_cannot_delete_self(client: AsyncClient, admin_token: str) -> None:
    me = await client.get(f"{API_PREFIX}/users/me", headers=auth_headers(admin_token))
    user_id = me.json()["id"]

    response = await client.delete(
        f"{API_PREFIX}/users/{user_id}", headers=auth_headers(admin_token)
    )

    assert response.status_code == 409
    assert "собственную" in response.json()["detail"]


async def test_invalid_payload_rejected(client: AsyncClient, admin_token: str) -> None:
    payload = await _user_payload(client, admin_token)
    payload["password"] = "short"

    response = await client.post(
        f"{API_PREFIX}/users", json=payload, headers=auth_headers(admin_token)
    )

    assert response.status_code == 422


async def test_change_password_requires_current_password(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    wrong = await client.post(
        f"{API_PREFIX}/users/me/password",
        json={"current_password": "wrong-current-pass", "new_password": "new-secure-pass-456"},
        headers=headers,
    )
    assert wrong.status_code == 422, wrong.text
    assert wrong.json()["detail"] == "Текущий пароль указан неверно"

    too_short = await client.post(
        f"{API_PREFIX}/users/me/password",
        json={"current_password": ADMIN_PASSWORD, "new_password": "short"},
        headers=headers,
    )
    assert too_short.status_code == 422, too_short.text


async def test_change_password_and_login_with_new_password(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    changed = await client.post(
        f"{API_PREFIX}/users/me/password",
        json={"current_password": ADMIN_PASSWORD, "new_password": "new-secure-pass-456"},
        headers=headers,
    )
    assert changed.status_code == 204, changed.text

    old_login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": ADMIN_LOGIN, "password": ADMIN_PASSWORD},
    )
    assert old_login.status_code == 400, old_login.text

    new_login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": ADMIN_LOGIN, "password": "new-secure-pass-456"},
    )
    assert new_login.status_code == 200, new_login.text

    # Возвращаем исходный пароль, чтобы остальные тесты не зависели от порядка.
    restored_headers = auth_headers(new_login.json()["access_token"])
    restore = await client.post(
        f"{API_PREFIX}/users/me/password",
        json={"current_password": "new-secure-pass-456", "new_password": ADMIN_PASSWORD},
        headers=restored_headers,
    )
    assert restore.status_code == 204, restore.text
