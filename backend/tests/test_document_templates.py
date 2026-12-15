"""Тесты справочника шаблонов документов."""

from __future__ import annotations

from typing import Any

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

DOCX_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

UPLOAD_CONTENT = b"PK\x03\x04 uploaded template"
UPLOAD_NAME = "my-template.docx"


async def _list_templates(client: AsyncClient, token: str) -> list[dict[str, Any]]:
    response = await client.get(f"{API_PREFIX}/templates", headers=auth_headers(token))
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body["items"]


async def _by_code(client: AsyncClient, token: str, code: str) -> dict[str, Any]:
    items = await _list_templates(client, token)
    return next(item for item in items if item["code"] == code)


async def test_list_returns_system_templates(client: AsyncClient, admin_token: str) -> None:
    """Справочник содержит системные шаблоны рабочих программ с группами."""
    response = await client.get(f"{API_PREFIX}/templates", headers=auth_headers(admin_token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == len(body["items"])
    codes = [item["code"] for item in body["items"]]
    assert "work_program_base" in codes
    assert "work_program_professional_module" in codes
    assert all(item["group"] in {"work_programs", "calendar_plans"} for item in body["items"])


async def test_base_template_has_default_file(client: AsyncClient, admin_token: str) -> None:
    """Базовый шаблон инициализируется файлом по умолчанию из backend."""
    base = await _by_code(client, admin_token, "work_program_base")
    assert base["file"] is not None
    assert base["file"]["original_name"].endswith(".docx")
    assert base["file"]["size"] > 0


async def test_download_template_file(client: AsyncClient, admin_token: str) -> None:
    """Файл шаблона скачивается с исходным именем."""
    base = await _by_code(client, admin_token, "work_program_base")
    response = await client.get(
        f"{API_PREFIX}/templates/{base['id']}/file", headers=auth_headers(admin_token)
    )
    assert response.status_code == 200, response.text
    assert len(response.content) == base["file"]["size"]
    assert "attachment" in response.headers["content-disposition"]


async def test_upload_replaces_file(client: AsyncClient, admin_token: str) -> None:
    """Загрузка своей версии заменяет файл, но не создаёт новую запись шаблона."""
    before = await _list_templates(client, admin_token)
    template = await _by_code(client, admin_token, "work_program_professional_module")
    assert template["file"] is None

    response = await client.post(
        f"{API_PREFIX}/templates/{template['id']}/file",
        files={"file": (UPLOAD_NAME, UPLOAD_CONTENT, DOCX_CONTENT_TYPE)},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["file"]["original_name"] == UPLOAD_NAME
    assert body["file"]["size"] == len(UPLOAD_CONTENT)

    after = await _list_templates(client, admin_token)
    assert len(after) == len(before)

    downloaded = await client.get(
        f"{API_PREFIX}/templates/{template['id']}/file", headers=auth_headers(admin_token)
    )
    assert downloaded.status_code == 200, downloaded.text
    assert downloaded.content == UPLOAD_CONTENT


async def test_upload_requires_manage_permission(client: AsyncClient, admin_token: str) -> None:
    """Пользователь с правом только чтения не может загружать шаблоны."""
    headers = auth_headers(admin_token)
    roles = await client.get(f"{API_PREFIX}/roles", headers=headers)
    role = next(role for role in roles.json() if role["code"] == "user")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "templates-viewer",
            "email": "templates-viewer@example.com",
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
        data={"username": "templates-viewer", "password": "secure-pass-123"},
    )
    assert login.status_code == 200, login.text
    viewer_token: str = login.json()["access_token"]
    viewer_headers = auth_headers(viewer_token)

    template = await _by_code(client, viewer_token, "work_program_base")
    response = await client.post(
        f"{API_PREFIX}/templates/{template['id']}/file",
        files={"file": (UPLOAD_NAME, UPLOAD_CONTENT, DOCX_CONTENT_TYPE)},
        headers=viewer_headers,
    )
    assert response.status_code == 403, response.text


async def test_upload_rejects_non_docx(client: AsyncClient, admin_token: str) -> None:
    """Загрузить можно только DOCX-файл шаблона."""
    template = await _by_code(client, admin_token, "work_program_professional_module")
    response = await client.post(
        f"{API_PREFIX}/templates/{template['id']}/file",
        files={"file": ("template.txt", b"text", "text/plain")},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422, response.text


async def test_download_missing_file_returns_404(client: AsyncClient, admin_token: str) -> None:
    """У шаблона без файла скачивание возвращает ошибку «не найден»."""
    template = await _by_code(client, admin_token, "work_program_professional_module")
    response = await client.get(
        f"{API_PREFIX}/templates/{template['id']}/file", headers=auth_headers(admin_token)
    )
    assert response.status_code == 404, response.text


async def test_templates_have_no_create_endpoint(client: AsyncClient, admin_token: str) -> None:
    """Новые записи шаблонов нельзя создать через API."""
    response = await client.post(
        f"{API_PREFIX}/templates", json={}, headers=auth_headers(admin_token)
    )
    assert response.status_code == 405, response.text
