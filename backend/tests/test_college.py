"""Реквизиты образовательной организации."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers


async def test_get_college_profile_defaults(client: AsyncClient, admin_token: str) -> None:
    response = await client.get(f"{API_PREFIX}/college", headers=auth_headers(admin_token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ministry_name"] == "Министерство образования Кузбасса"
    assert body["organization_name"] == ""
    assert body["organization_short_name"] == ""


async def test_update_college_profile(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    updated = await client.put(
        f"{API_PREFIX}/college",
        json={
            "ministry_name": "Министерство образования Кузбасса",
            "organization_name": "Государственное профессиональное образовательное учреждение",
            "organization_short_name": "ГПОУ",
        },
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["organization_short_name"] == "ГПОУ"

    fetched = await client.get(f"{API_PREFIX}/college", headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["organization_name"].startswith("Государственное")


async def test_college_requires_directories_permission(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    roles = await client.get(f"{API_PREFIX}/roles", headers=headers)
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "college-viewer",
            "email": "college-viewer@example.com",
            "full_name": "Наблюдатель",
            "password": "secure-pass-123",
            "role_id": user_role["id"],
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "college-viewer", "password": "secure-pass-123"},
    )
    viewer_headers = auth_headers(login.json()["access_token"])

    assert (await client.get(f"{API_PREFIX}/college", headers=viewer_headers)).status_code == 403
    assert (
        await client.put(
            f"{API_PREFIX}/college",
            json={
                "ministry_name": "Министерство",
                "organization_name": "Организация",
                "organization_short_name": "Орг",
            },
            headers=viewer_headers,
        )
    ).status_code == 403
