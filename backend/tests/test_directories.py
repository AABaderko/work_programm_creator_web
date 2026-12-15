"""Тесты справочников (должности, ЦМК, отделения) и связи с пользователями."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers


async def test_system_positions_seeded_and_protected(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    response = await client.get(f"{API_PREFIX}/positions", headers=headers)

    assert response.status_code == 200
    positions = response.json()
    codes = {position["code"] for position in positions}
    assert {"teacher", "deputy_ur", "head_umr", "deputy_uvr"} <= codes
    assert all(position["is_system"] for position in positions)

    teacher = next(position for position in positions if position["code"] == "teacher")
    deleted = await client.delete(f"{API_PREFIX}/positions/{teacher['id']}", headers=headers)
    assert deleted.status_code == 409
    assert "Системную должность" in deleted.json()["detail"]


async def test_custom_position_crud(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    created = await client.post(
        f"{API_PREFIX}/positions",
        json={"code": "laborant", "name": "Лаборант"},
        headers=headers,
    )
    assert created.status_code == 201, created.text
    position = created.json()
    assert position["is_system"] is False

    updated = await client.patch(
        f"{API_PREFIX}/positions/{position['id']}",
        json={"name": "Старший лаборант"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Старший лаборант"

    deleted = await client.delete(f"{API_PREFIX}/positions/{position['id']}", headers=headers)
    assert deleted.status_code == 204


async def test_system_position_code_cannot_be_changed(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    positions = (await client.get(f"{API_PREFIX}/positions", headers=headers)).json()
    teacher = next(position for position in positions if position["code"] == "teacher")

    renamed = await client.patch(
        f"{API_PREFIX}/positions/{teacher['id']}",
        json={"name": "Преподаватель-методист"},
        headers=headers,
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Преподаватель-методист"

    denied = await client.patch(
        f"{API_PREFIX}/positions/{teacher['id']}",
        json={"code": "teacher_renamed"},
        headers=headers,
    )
    assert denied.status_code == 409
    assert denied.json()["detail"] == "Код системной должности нельзя изменить"


async def test_system_cmks_and_departments_seeded(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)

    cmks = await client.get(f"{API_PREFIX}/cmks", headers=headers)
    assert cmks.status_code == 200
    cmk_items = cmks.json()
    assert {cmk["code"] for cmk in cmk_items} == {"АИТ", "ДИТ", "ТПОП", "СЭД", "ТиМД", "ГД"}
    assert all(cmk["is_system"] is False for cmk in cmk_items)
    assert all(cmk["chair"] is None for cmk in cmk_items)

    departments = await client.get(f"{API_PREFIX}/departments", headers=headers)
    assert departments.status_code == 200
    department_items = departments.json()
    assert {department["code"] for department in department_items} == {"АИТ", "ДИТ", "ТПОП"}
    assert all(department["is_system"] is False for department in department_items)
    assert all(department["head"] is None for department in department_items)


async def test_assign_cmk_chair_and_department_head(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    me = await client.get(f"{API_PREFIX}/users/me", headers=headers)
    admin_id = me.json()["id"]

    cmks = (await client.get(f"{API_PREFIX}/cmks", headers=headers)).json()
    cmk = next(item for item in cmks if item["code"] == "АИТ")
    departments = (await client.get(f"{API_PREFIX}/departments", headers=headers)).json()
    department = next(item for item in departments if item["code"] == "АИТ")

    updated_cmk = await client.patch(
        f"{API_PREFIX}/cmks/{cmk['id']}",
        json={"chair_id": admin_id},
        headers=headers,
    )
    assert updated_cmk.status_code == 200, updated_cmk.text
    assert updated_cmk.json()["chair"]["id"] == admin_id
    assert "department" not in updated_cmk.json()

    updated_department = await client.patch(
        f"{API_PREFIX}/departments/{department['id']}",
        json={"head_id": admin_id},
        headers=headers,
    )
    assert updated_department.status_code == 200
    assert updated_department.json()["head"]["id"] == admin_id

    cleared = await client.patch(
        f"{API_PREFIX}/cmks/{cmk['id']}", json={"chair_id": None}, headers=headers
    )
    assert cleared.status_code == 200
    assert cleared.json()["chair"] is None


async def test_teacher_must_belong_to_cmk(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    positions = (await client.get(f"{API_PREFIX}/positions", headers=headers)).json()
    teacher = next(position for position in positions if position["code"] == "teacher")
    roles = (await client.get(f"{API_PREFIX}/roles", headers=headers)).json()
    user_role = next(role for role in roles if role["code"] == "user")

    payload = {
        "login": "teacher1",
        "email": "teacher1@example.com",
        "last_name": "Петров",
        "first_name": "Пётр",
        "patronymic": "Петрович",
        "password": "teacher-pass-123",
        "role_id": user_role["id"],
        "position_id": teacher["id"],
    }
    denied = await client.post(f"{API_PREFIX}/users", json=payload, headers=headers)
    assert denied.status_code == 409
    assert denied.json()["detail"] == "Преподаватель должен состоять в ЦМК"

    cmks = (await client.get(f"{API_PREFIX}/cmks", headers=headers)).json()
    cmk = next(item for item in cmks if item["code"] == "ГД")
    created = await client.post(
        f"{API_PREFIX}/users", json={**payload, "cmk_id": cmk["id"]}, headers=headers
    )
    assert created.status_code == 201, created.text
    user = created.json()
    assert user["full_name"] == "Петров Пётр Петрович"
    assert user["position"]["code"] == "teacher"
    assert user["cmk"]["code"] == "ГД"

    # Снятие ЦМК у преподавателя запрещено.
    removed = await client.patch(
        f"{API_PREFIX}/users/{user['id']}", json={"cmk_id": None}, headers=headers
    )
    assert removed.status_code == 409

    # Администрации ЦМК не обязательна.
    deputy = next(position for position in positions if position["code"] == "deputy_ur")
    admin_user = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "deputy1",
            "email": "deputy1@example.com",
            "last_name": "Сидорова",
            "first_name": "Анна",
            "patronymic": "Сергеевна",
            "password": "deputy-pass-123",
            "role_id": user_role["id"],
            "position_id": deputy["id"],
        },
        headers=headers,
    )
    assert admin_user.status_code == 201
    assert admin_user.json()["cmk"] is None


async def test_cmk_in_use_cannot_be_deleted(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    created = await client.post(
        f"{API_PREFIX}/cmks", json={"code": "Тест", "name": "Тестовая ЦМК"}, headers=headers
    )
    assert created.status_code == 201
    cmk = created.json()
    assert cmk["is_system"] is False

    positions = (await client.get(f"{API_PREFIX}/positions", headers=headers)).json()
    teacher = next(position for position in positions if position["code"] == "teacher")
    roles = (await client.get(f"{API_PREFIX}/roles", headers=headers)).json()
    user_role = next(role for role in roles if role["code"] == "user")
    user = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "member1",
            "email": "member1@example.com",
            "last_name": "Смирнов",
            "first_name": "Алексей",
            "patronymic": "Игоревич",
            "password": "member-pass-123",
            "role_id": user_role["id"],
            "position_id": teacher["id"],
            "cmk_id": cmk["id"],
        },
        headers=headers,
    )
    assert user.status_code == 201

    denied = await client.delete(f"{API_PREFIX}/cmks/{cmk['id']}", headers=headers)
    assert denied.status_code == 409

    await client.delete(f"{API_PREFIX}/users/{user.json()['id']}", headers=headers)
    deleted = await client.delete(f"{API_PREFIX}/cmks/{cmk['id']}", headers=headers)
    assert deleted.status_code == 204


async def test_seeded_cmk_and_department_can_be_deleted(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)

    cmks = (await client.get(f"{API_PREFIX}/cmks", headers=headers)).json()
    cmk = next(item for item in cmks if item["code"] == "ГД")
    cmk_delete = await client.delete(f"{API_PREFIX}/cmks/{cmk['id']}", headers=headers)
    assert cmk_delete.status_code == 204

    departments = (await client.get(f"{API_PREFIX}/departments", headers=headers)).json()
    department = next(item for item in departments if item["code"] == "ТПОП")
    department_delete = await client.delete(
        f"{API_PREFIX}/departments/{department['id']}", headers=headers
    )
    assert department_delete.status_code == 204
