"""Настройки внешнего вида сайта: палитра и логотип."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

LOGO_BYTES = b"\x89PNG\r\n\x1a\nfake-png-content"


async def _viewer_headers(client: AsyncClient, admin_token: str) -> dict[str, str]:
    """Заголовки пользователя без права directories:manage."""
    headers = auth_headers(admin_token)
    roles = await client.get(f"{API_PREFIX}/roles", headers=headers)
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "appearance-viewer",
            "email": "appearance-viewer@example.com",
            "full_name": "Наблюдатель",
            "password": "secure-pass-123",
            "role_id": user_role["id"],
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "appearance-viewer", "password": "secure-pass-123"},
    )
    return auth_headers(login.json()["access_token"])


async def test_get_appearance_defaults(client: AsyncClient, admin_token: str) -> None:
    response = await client.get(f"{API_PREFIX}/appearance", headers=auth_headers(admin_token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["theme"] == "default"
    assert body["site_name"] == "Work Program Creator"
    assert body["logo_backdrop"] is True
    assert body["logo_file_id"] is None
    assert body["favicon_file_id"] is None


async def test_update_theme_requires_permission(client: AsyncClient, admin_token: str) -> None:
    viewer_headers = await _viewer_headers(client, admin_token)
    denied = await client.put(
        f"{API_PREFIX}/appearance",
        json={
            "theme": "blue",
            "site_name": "Work Program Creator",
            "logo_backdrop": True,
        },
        headers=viewer_headers,
    )
    assert denied.status_code == 403


async def test_update_theme_and_site_name(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    updated = await client.put(
        f"{API_PREFIX}/appearance",
        json={
            "theme": "blue",
            "site_name": "Рабочие программы",
            "logo_backdrop": False,
        },
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["theme"] == "blue"
    assert updated.json()["site_name"] == "Рабочие программы"
    assert updated.json()["logo_backdrop"] is False

    fetched = await client.get(f"{API_PREFIX}/appearance", headers=headers)
    assert fetched.json()["theme"] == "blue"
    assert fetched.json()["site_name"] == "Рабочие программы"
    assert fetched.json()["logo_backdrop"] is False


async def test_unknown_theme_rejected(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    response = await client.put(
        f"{API_PREFIX}/appearance",
        json={"theme": "rainbow", "site_name": "Work Program Creator", "logo_backdrop": True},
        headers=headers,
    )
    assert response.status_code == 422, response.text


async def test_empty_site_name_rejected(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    response = await client.put(
        f"{API_PREFIX}/appearance",
        json={"theme": "default", "site_name": "", "logo_backdrop": True},
        headers=headers,
    )
    assert response.status_code == 422, response.text


async def test_logo_requires_permission(client: AsyncClient, admin_token: str) -> None:
    viewer_headers = await _viewer_headers(client, admin_token)
    denied = await client.post(
        f"{API_PREFIX}/appearance/logo",
        files={"file": ("logo.png", LOGO_BYTES, "image/png")},
        headers=viewer_headers,
    )
    assert denied.status_code == 403


async def test_logo_lifecycle(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)

    missing = await client.get(f"{API_PREFIX}/appearance/logo", headers=headers)
    assert missing.status_code == 404

    uploaded = await client.post(
        f"{API_PREFIX}/appearance/logo",
        files={"file": ("logo.png", LOGO_BYTES, "image/png")},
        headers=headers,
    )
    assert uploaded.status_code == 200, uploaded.text
    logo_id = uploaded.json()["logo_file_id"]
    assert logo_id is not None

    downloaded = await client.get(f"{API_PREFIX}/appearance/logo", headers=headers)
    assert downloaded.status_code == 200
    assert downloaded.headers["content-type"] == "image/png"
    assert downloaded.content == LOGO_BYTES

    non_image = await client.post(
        f"{API_PREFIX}/appearance/logo",
        files={"file": ("doc.txt", b"text", "text/plain")},
        headers=headers,
    )
    assert non_image.status_code == 422, non_image.text

    removed = await client.delete(f"{API_PREFIX}/appearance/logo", headers=headers)
    assert removed.status_code == 200, removed.text
    assert removed.json()["logo_file_id"] is None

    again = await client.get(f"{API_PREFIX}/appearance/logo", headers=headers)
    assert again.status_code == 404


async def test_favicon_lifecycle(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)

    missing = await client.get(f"{API_PREFIX}/appearance/favicon", headers=headers)
    assert missing.status_code == 404

    uploaded = await client.post(
        f"{API_PREFIX}/appearance/favicon",
        files={"file": ("favicon.png", LOGO_BYTES, "image/png")},
        headers=headers,
    )
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["favicon_file_id"] is not None

    downloaded = await client.get(f"{API_PREFIX}/appearance/favicon", headers=headers)
    assert downloaded.status_code == 200
    assert downloaded.headers["content-type"] == "image/png"
    assert downloaded.content == LOGO_BYTES

    non_image = await client.post(
        f"{API_PREFIX}/appearance/favicon",
        files={"file": ("doc.txt", b"text", "text/plain")},
        headers=headers,
    )
    assert non_image.status_code == 422, non_image.text

    removed = await client.delete(f"{API_PREFIX}/appearance/favicon", headers=headers)
    assert removed.status_code == 200, removed.text
    assert removed.json()["favicon_file_id"] is None

    again = await client.get(f"{API_PREFIX}/appearance/favicon", headers=headers)
    assert again.status_code == 404
