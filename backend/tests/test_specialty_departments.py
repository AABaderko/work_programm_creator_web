"""Справочник кодов специальностей и отделений."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers
from tests.test_educational_plans import PLAN_XML, _import


async def test_codes_are_added_from_plans_once(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    first = await _import(client, admin_token)
    assert first.status_code == 201, first.text

    other_year = PLAN_XML.replace('year_begin="2026"', 'year_begin="2027"')
    second = await _import(client, admin_token, other_year, "000группа 957_название.osf")
    assert second.status_code == 201, second.text

    response = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["total"] == 1
    assert response.json()["items"][0]["spec_code"] == "09.02.06"
    assert response.json()["items"][0]["spec_name"] == "Сетевое и системное администрирование"
    assert response.json()["items"][0]["department_id"] is None


async def test_assign_department_and_order_unassigned_first(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    assert (await _import(client, admin_token)).status_code == 201
    other_spec = PLAN_XML.replace('spec_shifr="09.02.06"', 'spec_shifr="44.02.02"')
    created = await _import(client, admin_token, other_spec, "000группа 756_название.osf")
    assert created.status_code == 201, created.text

    response = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert response.json()["total"] == 2
    assert [item["spec_code"] for item in items] == ["09.02.06", "44.02.02"]

    departments = (await client.get(f"{API_PREFIX}/departments", headers=headers)).json()
    department = departments[0]
    target = items[0]

    assigned = await client.patch(
        f"{API_PREFIX}/specialty-departments/{target['id']}",
        json={"department_id": department["id"]},
        headers=headers,
    )
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["department_id"] == department["id"]
    assert assigned.json()["spec_name"] == "Сетевое и системное администрирование"

    ordered = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert [item["spec_code"] for item in ordered.json()["items"]] == ["44.02.02", "09.02.06"]

    cleared = await client.patch(
        f"{API_PREFIX}/specialty-departments/{target['id']}",
        json={"department_id": None},
        headers=headers,
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["department_id"] is None

    ordered_again = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert [item["spec_code"] for item in ordered_again.json()["items"]] == [
        "09.02.06",
        "44.02.02",
    ]


async def test_assign_department_validates_references(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    assert (await _import(client, admin_token)).status_code == 201
    item = (await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)).json()[
        "items"
    ][0]

    missing_department = await client.patch(
        f"{API_PREFIX}/specialty-departments/{item['id']}",
        json={"department_id": "00000000-0000-4000-8000-000000000000"},
        headers=headers,
    )
    assert missing_department.status_code == 404

    missing_specialty = await client.patch(
        f"{API_PREFIX}/specialty-departments/00000000-0000-4000-8000-000000000000",
        json={"department_id": None},
        headers=headers,
    )
    assert missing_specialty.status_code == 404


async def test_spec_name_is_taken_from_plan_and_parentheses_are_removed(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    plan_xml = PLAN_XML.replace(
        'spec_name="Сетевое и системное администрирование"',
        'spec_name="Первое название (направленность Эксплуатация облачных сервисов)"',
    )
    created = await _import(client, admin_token, plan_xml)
    assert created.status_code == 201, created.text

    codes = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert codes.status_code == 200
    assert codes.json()["items"][0]["spec_name"] == "Первое название"


async def test_code_removed_only_after_last_plan_deleted(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    first = await _import(client, admin_token)
    assert first.status_code == 201, first.text
    other_year = PLAN_XML.replace('year_begin="2026"', 'year_begin="2027"')
    second = await _import(client, admin_token, other_year, "000группа 957_название.osf")
    assert second.status_code == 201, second.text

    codes = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert [item["spec_code"] for item in codes.json()["items"]] == ["09.02.06"]

    deleted = await client.delete(
        f"{API_PREFIX}/educational-plans/{first.json()['id']}", headers=headers
    )
    assert deleted.status_code == 204
    codes = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert [item["spec_code"] for item in codes.json()["items"]] == ["09.02.06"]

    deleted = await client.delete(
        f"{API_PREFIX}/educational-plans/{second.json()['id']}", headers=headers
    )
    assert deleted.status_code == 204
    codes = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert codes.json()["total"] == 0


async def test_code_removed_when_plan_spec_code_changes(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    created = await _import(client, admin_token)
    assert created.status_code == 201, created.text

    updated = await client.patch(
        f"{API_PREFIX}/educational-plans/{created.json()['id']}",
        json={"spec_code": "44.02.02"},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text

    codes = await client.get(f"{API_PREFIX}/specialty-departments", headers=headers)
    assert [item["spec_code"] for item in codes.json()["items"]] == ["44.02.02"]
