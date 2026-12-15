"""Настройки внешнего вида сайта: палитра и логотип."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

LOGO_BYTES = b"\x89PNG\r\n\x1a\nfake-png-content"


async def _role_headers(
    client: AsyncClient, admin_token: str, role_code: str, login_name: str
) -> dict[str, str]:
    """Заголовки пользователя с заданной системной ролью."""
    headers = auth_headers(admin_token)
    roles = await client.get(f"{API_PREFIX}/roles", headers=headers)
    role = next(role for role in roles.json() if role["code"] == role_code)
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": login_name,
            "email": f"{login_name}@example.com",
            "last_name": "Наблюдатель",
            "first_name": "Наблюдатель",
            "password": "secure-pass-123",
            "role_id": role["id"],
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": login_name, "password": "secure-pass-123"},
    )
    return auth_headers(login.json()["access_token"])


async def _viewer_headers(client: AsyncClient, admin_token: str) -> dict[str, str]:
    """Заголовки пользователя без права appearance:manage."""
    return await _role_headers(client, admin_token, "user", "appearance-viewer")


async def _manager_headers(client: AsyncClient, admin_token: str) -> dict[str, str]:
    """Заголовки менеджера: права appearance:manage у него нет."""
    return await _role_headers(client, admin_token, "manager", "appearance-manager")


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


async def test_manager_denied_appearance_management(client: AsyncClient, admin_token: str) -> None:
    """Менеджер не может менять название сайта, логотип и favicon."""
    manager_headers = await _manager_headers(client, admin_token)

    denied_theme = await client.put(
        f"{API_PREFIX}/appearance",
        json={"theme": "blue", "site_name": "Другое название", "logo_backdrop": True},
        headers=manager_headers,
    )
    assert denied_theme.status_code == 403, denied_theme.text
    assert denied_theme.json()["detail"] == "Требуется право: appearance:manage"

    denied_logo = await client.post(
        f"{API_PREFIX}/appearance/logo",
        files={"file": ("logo.png", LOGO_BYTES, "image/png")},
        headers=manager_headers,
    )
    assert denied_logo.status_code == 403

    denied_favicon = await client.post(
        f"{API_PREFIX}/appearance/favicon",
        files={"file": ("favicon.png", LOGO_BYTES, "image/png")},
        headers=manager_headers,
    )
    assert denied_favicon.status_code == 403

    denied_delete = await client.delete(f"{API_PREFIX}/appearance/logo", headers=manager_headers)
    assert denied_delete.status_code == 403

    fetched = await client.get(f"{API_PREFIX}/appearance", headers=auth_headers(admin_token))
    assert fetched.json()["site_name"] == "Work Program Creator"
    assert fetched.json()["logo_file_id"] is None


async def test_my_appearance_defaults(client: AsyncClient, admin_token: str) -> None:
    """При первом обращении личные настройки имеют значения по умолчанию."""
    headers = auth_headers(admin_token)
    response = await client.get(f"{API_PREFIX}/appearance/me", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["theme"] is None
    assert body["mode"] == "system"


async def test_update_my_appearance(client: AsyncClient, admin_token: str) -> None:
    """Пользователь без права appearance:manage может менять свои настройки."""
    viewer_headers = await _viewer_headers(client, admin_token)

    updated = await client.put(
        f"{API_PREFIX}/appearance/me",
        json={"theme": "violet", "mode": "dark"},
        headers=viewer_headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["theme"] == "violet"
    assert updated.json()["mode"] == "dark"

    fetched = await client.get(f"{API_PREFIX}/appearance/me", headers=viewer_headers)
    assert fetched.json()["theme"] == "violet"
    assert fetched.json()["mode"] == "dark"

    # Личные настройки не меняют тему сайта по умолчанию.
    site = await client.get(f"{API_PREFIX}/appearance", headers=auth_headers(admin_token))
    assert site.json()["theme"] == "default"


async def test_my_appearance_isolated_per_user(client: AsyncClient, admin_token: str) -> None:
    """Настройки одного пользователя не видны другому."""
    viewer_headers = await _viewer_headers(client, admin_token)
    manager_headers = await _manager_headers(client, admin_token)

    updated = await client.put(
        f"{API_PREFIX}/appearance/me",
        json={"theme": "teal", "mode": "light"},
        headers=viewer_headers,
    )
    assert updated.status_code == 200, updated.text

    manager_me = await client.get(f"{API_PREFIX}/appearance/me", headers=manager_headers)
    assert manager_me.json()["theme"] is None
    assert manager_me.json()["mode"] == "system"


async def test_my_appearance_inherit_site_theme(client: AsyncClient, admin_token: str) -> None:
    """theme=None означает «как на сайте» и является значением по умолчанию."""
    headers = auth_headers(admin_token)
    updated = await client.put(
        f"{API_PREFIX}/appearance/me",
        json={"theme": None, "mode": "dark"},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["theme"] is None
    assert updated.json()["mode"] == "dark"


async def test_my_appearance_unknown_theme_rejected(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    response = await client.put(
        f"{API_PREFIX}/appearance/me",
        json={"theme": "rainbow", "mode": "system"},
        headers=headers,
    )
    assert response.status_code == 422, response.text


async def test_my_appearance_unknown_mode_rejected(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    response = await client.put(
        f"{API_PREFIX}/appearance/me",
        json={"theme": "blue", "mode": "sepia"},
        headers=headers,
    )
    assert response.status_code == 422, response.text


async def test_my_appearance_requires_auth(client: AsyncClient) -> None:
    response = await client.get(f"{API_PREFIX}/appearance/me")
    assert response.status_code == 401
