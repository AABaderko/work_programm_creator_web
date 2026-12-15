"""Тесты справочника печатных и электронных изданий."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

NEW_USER = {
    "login": "sidorov",
    "email": "sidorov@example.com",
    "last_name": "Сидоров",
    "first_name": "Сидор",
    "patronymic": "Сидорович",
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


async def test_create_book_builds_gost_reference(client: AsyncClient, admin_token: str) -> None:
    response = await client.post(
        f"{API_PREFIX}/publications",
        json={
            "kind": "book",
            "title": "Русский язык",
            "title_info": "учебник",
            "authors": "Иванов И. И.",
            "responsibility": "под ред. Петрова П. П.",
            "edition_info": "2-е изд., перераб. и доп.",
            "place": "Москва",
            "publisher": "Наука",
            "year": 2020,
            "pages": "400",
            "physical_info": "ил.",
            "series": "Среднее профессиональное образование",
            "isbn": "978-5-02-000000-0",
        },
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201, response.text
    publication = response.json()
    assert publication["reference"] == (
        "Иванов И. И. Русский язык : учебник / под ред. Петрова П. П. — "
        "2-е изд., перераб. и доп. — Москва : Наука, 2020. — 400 с. : ил. — "
        "(Среднее профессиональное образование). — ISBN 978-5-02-000000-0. — "
        "Текст : непосредственный"
    )
    assert publication["url"] == ""


async def test_electronic_requires_url(client: AsyncClient, admin_token: str) -> None:
    def messages(response_text: str) -> str:
        detail = response_text
        if isinstance(detail, str):
            return detail
        return "; ".join(str(item) for item in detail)

    missing_url = await client.post(
        f"{API_PREFIX}/publications",
        json={"kind": "electronic", "title": "Портал", "url": ""},
        headers=auth_headers(admin_token),
    )
    assert missing_url.status_code == 422
    assert "Для электронного ресурса укажите URL" in messages(missing_url.json()["detail"])

    # Дата обращения в справочник не пишется: она своя у каждой рабочей программы.
    created = await client.post(
        f"{API_PREFIX}/publications",
        json={
            "kind": "electronic",
            "title": "Портал",
            "publisher": "Колледж",
            "year": 2026,
            "url": "https://portal.example.com",
        },
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 201, created.text
    assert created.json()["reference"] == (
        "Портал. — Колледж, 2026. — Текст : электронный. — URL: https://portal.example.com"
    )


async def test_list_sorted_by_gost_sections(client: AsyncClient, admin_token: str) -> None:
    for payload in (
        {"kind": "book", "title": "Язык программирования", "year": 2021},
        {
            "kind": "electronic",
            "title": "Портал",
            "url": "https://portal.example.com",
        },
        {
            "kind": "book",
            "title": "Networking",
            "language": "foreign",
            "year": 2019,
        },
        {"kind": "normative", "title": "ГОСТ Р 7.0.100-2018", "place": "Москва", "year": 2018},
    ):
        created = await client.post(
            f"{API_PREFIX}/publications",
            json=payload,
            headers=auth_headers(admin_token),
        )
        assert created.status_code == 201, created.text

    listed = await client.get(f"{API_PREFIX}/publications", headers=auth_headers(admin_token))
    assert listed.status_code == 200, listed.text
    body: Mapping[str, Any] = listed.json()
    assert body["total"] == 4
    titles = [item["title"] for item in body["items"]]
    assert titles == [
        "ГОСТ Р 7.0.100-2018",
        "Язык программирования",
        "Networking",
        "Портал",
    ]

    searched = await client.get(
        f"{API_PREFIX}/publications",
        params={"search": "Портал"},
        headers=auth_headers(admin_token),
    )
    assert searched.status_code == 200, searched.text
    assert [item["title"] for item in searched.json()["items"]] == ["Портал"]


async def test_update_rebuilds_reference(client: AsyncClient, admin_token: str) -> None:
    created = await client.post(
        f"{API_PREFIX}/publications",
        json={"kind": "article", "title": "Методика обучения", "pages": "64–77"},
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 201, created.text
    publication = created.json()
    assert publication["reference"] == ("Методика обучения. — С. 64–77. — Текст : непосредственный")

    updated = await client.patch(
        f"{API_PREFIX}/publications/{publication['id']}",
        json={
            "authors": "Петров П. П.",
            "container_title": "Среднее профессиональное образование",
            "year": 2020,
            "issue": "3",
        },
        headers=auth_headers(admin_token),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["reference"] == (
        "Петров П. П. Методика обучения // Среднее профессиональное образование. — "
        "2020. — № 3. — С. 64–77. — Текст : непосредственный"
    )


async def test_only_author_or_privileged_can_edit(client: AsyncClient, admin_token: str) -> None:
    admin_created = await client.post(
        f"{API_PREFIX}/publications",
        json={"kind": "book", "title": "Чужой источник"},
        headers=auth_headers(admin_token),
    )
    assert admin_created.status_code == 201, admin_created.text
    foreign_id = admin_created.json()["id"]

    user_token = await _create_user_token(client, admin_token)
    forbidden = await client.patch(
        f"{API_PREFIX}/publications/{foreign_id}",
        json={"title": "Взломано"},
        headers=auth_headers(user_token),
    )
    assert forbidden.status_code == 403, forbidden.text
    forbidden_delete = await client.delete(
        f"{API_PREFIX}/publications/{foreign_id}",
        headers=auth_headers(user_token),
    )
    assert forbidden_delete.status_code == 403, forbidden_delete.text

    own = await client.post(
        f"{API_PREFIX}/publications",
        json={"kind": "book", "title": "Свой источник"},
        headers=auth_headers(user_token),
    )
    assert own.status_code == 201, own.text
    updated = await client.patch(
        f"{API_PREFIX}/publications/{own.json()['id']}",
        json={"title": "Свой источник (исправлено)"},
        headers=auth_headers(user_token),
    )
    assert updated.status_code == 200, updated.text
    deleted = await client.delete(
        f"{API_PREFIX}/publications/{own.json()['id']}",
        headers=auth_headers(user_token),
    )
    assert deleted.status_code == 204, deleted.text
