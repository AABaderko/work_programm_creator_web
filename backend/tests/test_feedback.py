"""Тесты обратной связи: отправка, ответы администратора и уведомления."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

NEW_USER = {
    "login": "feedback-user",
    "email": "feedback-user@example.com",
    "last_name": "Петров",
    "first_name": "Пётр",
    "patronymic": "Петрович",
    "password": "secure-pass-123",
}


async def _create_user_token(client: AsyncClient, admin_token: str) -> str:
    roles = await client.get(f"{API_PREFIX}/roles", headers=auth_headers(admin_token))
    assert roles.status_code == 200, roles.text
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={**NEW_USER, "role_id": user_role["id"]},
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 201, created.text
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": NEW_USER["login"], "password": NEW_USER["password"]},
    )
    assert login.status_code == 200, login.text
    token: str = login.json()["access_token"]
    return token


def _feedback_payload() -> dict[str, object]:
    return {
        "type": "error",
        "page_url": "/work-programs/42?tab=themes",
        "page_title": "Рабочие программы",
        "message": "При сохранении темы появляется ошибка и данные не сохраняются.",
        "error_details": "TypeError: Cannot read properties of undefined (reading 'id')",
    }


async def test_user_submits_feedback_and_admin_sees_it(
    client: AsyncClient, admin_token: str
) -> None:
    user_token = await _create_user_token(client, admin_token)

    created = await client.post(
        f"{API_PREFIX}/feedback",
        json=_feedback_payload(),
        headers=auth_headers(user_token),
    )
    assert created.status_code == 201, created.text
    feedback = created.json()
    assert feedback["status"] == "new"
    assert feedback["type"] == "error"
    assert feedback["page_url"] == "/work-programs/42?tab=themes"
    assert feedback["admin_reply"] == ""
    assert feedback["user"]["login"] == NEW_USER["login"]

    forbidden = await client.get(f"{API_PREFIX}/feedback", headers=auth_headers(user_token))
    assert forbidden.status_code == 403, forbidden.text

    listed = await client.get(f"{API_PREFIX}/feedback", headers=auth_headers(admin_token))
    assert listed.status_code == 200, listed.text
    body = listed.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == feedback["id"]
    assert body["items"][0]["user"]["short_name"] == "Петров П.П."


async def test_admin_reply_notifies_user_until_read(client: AsyncClient, admin_token: str) -> None:
    user_token = await _create_user_token(client, admin_token)
    created = await client.post(
        f"{API_PREFIX}/feedback",
        json=_feedback_payload(),
        headers=auth_headers(user_token),
    )
    assert created.status_code == 201, created.text
    feedback_id = created.json()["id"]

    replied = await client.post(
        f"{API_PREFIX}/feedback/{feedback_id}/reply",
        json={"reply": "Исправлено в обновлении, обновите страницу."},
        headers=auth_headers(admin_token),
    )
    assert replied.status_code == 200, replied.text
    assert replied.json()["status"] == "answered"
    assert replied.json()["admin_reply"] == "Исправлено в обновлении, обновите страницу."
    assert replied.json()["replied_by"]["login"] == "admin"
    assert replied.json()["replied_at"] is not None

    unread = await client.get(
        f"{API_PREFIX}/feedback/unread-count", headers=auth_headers(user_token)
    )
    assert unread.status_code == 200, unread.text
    assert unread.json()["count"] == 1

    mine = await client.get(f"{API_PREFIX}/feedback/mine", headers=auth_headers(user_token))
    assert mine.status_code == 200, mine.text
    assert mine.json()["total"] == 1
    assert mine.json()["items"][0]["admin_reply"] == "Исправлено в обновлении, обновите страницу."

    read = await client.post(
        f"{API_PREFIX}/feedback/{feedback_id}/read",
        headers=auth_headers(user_token),
    )
    assert read.status_code == 200, read.text
    assert read.json()["user_read_at"] is not None

    unread_after = await client.get(
        f"{API_PREFIX}/feedback/unread-count", headers=auth_headers(user_token)
    )
    assert unread_after.json()["count"] == 0

    # Повторный ответ снова требует внимания пользователя.
    repeated = await client.post(
        f"{API_PREFIX}/feedback/{feedback_id}/reply",
        json={"reply": "Добавили ещё одно уточнение."},
        headers=auth_headers(admin_token),
    )
    assert repeated.status_code == 200, repeated.text
    unread_repeated = await client.get(
        f"{API_PREFIX}/feedback/unread-count", headers=auth_headers(user_token)
    )
    assert unread_repeated.json()["count"] == 1


async def test_user_cannot_reply_or_read_foreign_feedback(
    client: AsyncClient, admin_token: str
) -> None:
    user_token = await _create_user_token(client, admin_token)
    own = await client.post(
        f"{API_PREFIX}/feedback",
        json=_feedback_payload(),
        headers=auth_headers(user_token),
    )
    assert own.status_code == 201, own.text

    own_reply = await client.post(
        f"{API_PREFIX}/feedback/{own.json()['id']}/reply",
        json={"reply": "Пользователь не должен отвечать."},
        headers=auth_headers(user_token),
    )
    assert own_reply.status_code == 403, own_reply.text

    admin_feedback = await client.post(
        f"{API_PREFIX}/feedback",
        json={**_feedback_payload(), "type": "question"},
        headers=auth_headers(admin_token),
    )
    assert admin_feedback.status_code == 201, admin_feedback.text
    foreign_read = await client.post(
        f"{API_PREFIX}/feedback/{admin_feedback.json()['id']}/read",
        headers=auth_headers(user_token),
    )
    assert foreign_read.status_code == 404, foreign_read.text


async def test_feedback_validation(client: AsyncClient, admin_token: str) -> None:
    short_message = await client.post(
        f"{API_PREFIX}/feedback",
        json={**_feedback_payload(), "message": "мало"},
        headers=auth_headers(admin_token),
    )
    assert short_message.status_code == 422, short_message.text

    bad_url = await client.post(
        f"{API_PREFIX}/feedback",
        json={**_feedback_payload(), "page_url": "https://evil.example.com"},
        headers=auth_headers(admin_token),
    )
    assert bad_url.status_code == 422, bad_url.text

    bad_type = await client.post(
        f"{API_PREFIX}/feedback",
        json={**_feedback_payload(), "type": "unknown"},
        headers=auth_headers(admin_token),
    )
    assert bad_type.status_code == 422, bad_type.text

    created = await client.post(
        f"{API_PREFIX}/feedback",
        json=_feedback_payload(),
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 201, created.text
    empty_reply = await client.post(
        f"{API_PREFIX}/feedback/{created.json()['id']}/reply",
        json={"reply": "   "},
        headers=auth_headers(admin_token),
    )
    assert empty_reply.status_code == 422, empty_reply.text
