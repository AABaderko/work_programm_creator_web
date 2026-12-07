"""Тесты групп и аудиторий учебного плана."""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

PLAN_XML = """<?xml version="1.0" encoding="utf-8"?>
<Document type="РУП СПО" OST="4" FGOS4="True" LastWrite="16.06.2026 16:52:13">
  <Title spec_shifr="09.02.06" spec_name="Сетевое и системное администрирование"
         RYP_number="519" GOS_date="10.07.2023 0:00:00" year_begin="2026" ed_form="Очная">
    <Ratif RatifDocNum="4" RatifDate="25.05.2026" WhoRatif="ЦМК" />
  </Title>
  <Plan>
    <block code="2" index="ОП" name="ОБЩЕОБРАЗОВАТЕЛЬНАЯ ПОДГОТОВКА">
      <disc index="ОП.01" name="Русский язык" o_maxN="1" Cmptns="1" />
    </block>
  </Plan>
  <Competences>
    <item code="1" index="ОК 1" name="Выбирать способы решения задач" />
  </Competences>
  <Auditoriums>
    <Row num_order="1" name="                КАБИНЕТЫ:" />
    <Row num_order="2" name="Социально-гуманитарных  дисциплин" />
    <Row num_order="3" name="Актовый зал." />
    <Row num_order="4" name="                ЗАЛЫ:" />
    <Row num_order="5" name="Спортивный зал" />
    <Row num_order="6" name="Столовая;" />
  </Auditoriums>
</Document>
"""
FILE_NAME = "000группа 956_название.osf"


async def _import_plan(client: AsyncClient, token: str) -> dict[str, object]:
    response = await client.post(
        f"{API_PREFIX}/educational-plans/import",
        files={"file": (FILE_NAME, PLAN_XML.encode("utf-8"), "application/xml")},
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    plan: dict[str, object] = response.json()
    return plan


async def test_import_parses_auditoriums(client: AsyncClient, admin_token: str) -> None:
    plan = await _import_plan(client, admin_token)
    plan_id = str(plan["id"])
    headers = auth_headers(admin_token)
    groups = await client.get(
        f"{API_PREFIX}/auditorium-groups", params={"plan_id": plan_id}, headers=headers
    )
    assert groups.status_code == 200, groups.text
    assert [group["name"] for group in groups.json()["items"]] == ["Кабинеты", "Залы"]
    auditoriums = await client.get(
        f"{API_PREFIX}/auditoriums", params={"plan_id": plan_id}, headers=headers
    )
    assert auditoriums.status_code == 200, auditoriums.text
    items = auditoriums.json()["items"]
    assert [(item["num_order"], item["name"]) for item in items] == [
        (2, "Социально-гуманитарных дисциплин"),
        (3, "Актовый зал"),
        (5, "Спортивный зал"),
        (6, "Столовая"),
    ]
    group_by_name = {group["name"]: group["id"] for group in groups.json()["items"]}
    assert items[0]["group_id"] == group_by_name["Кабинеты"]
    assert items[1]["group_id"] == group_by_name["Кабинеты"]
    assert items[2]["group_id"] == group_by_name["Залы"]
    assert items[3]["group_id"] == group_by_name["Залы"]


async def test_group_and_auditorium_crud(client: AsyncClient, admin_token: str) -> None:
    plan = await _import_plan(client, admin_token)
    plan_id = str(plan["id"])
    headers = auth_headers(admin_token)
    # Новая группа.
    created_group = await client.post(
        f"{API_PREFIX}/auditorium-groups",
        json={"plan_id": plan_id, "name": "Лаборатории:"},
        headers=headers,
    )
    assert created_group.status_code == 201, created_group.text
    assert created_group.json()["name"] == "Лаборатории"
    # Дубликат группы запрещён.
    duplicate = await client.post(
        f"{API_PREFIX}/auditorium-groups",
        json={"plan_id": plan_id, "name": "лаборатории"},
        headers=headers,
    )
    assert duplicate.status_code == 409, duplicate.text
    # Аудитория в новой группе.
    group_id = created_group.json()["id"]
    created_auditorium = await client.post(
        f"{API_PREFIX}/auditoriums",
        json={"plan_id": plan_id, "group_id": group_id, "name": " Электротехники и электроники "},
        headers=headers,
    )
    assert created_auditorium.status_code == 201, created_auditorium.text
    auditorium = created_auditorium.json()
    assert auditorium["name"] == "Электротехники и электроники"
    assert auditorium["group_id"] == group_id
    assert auditorium["num_order"] == 7
    # Редактирование аудитории: название и перенос в другую группу.
    groups = await client.get(
        f"{API_PREFIX}/auditorium-groups", params={"plan_id": plan_id}, headers=headers
    )
    cabinets_id = next(
        group["id"] for group in groups.json()["items"] if group["name"] == "Кабинеты"
    )
    updated = await client.patch(
        f"{API_PREFIX}/auditoriums/{auditorium['id']}",
        json={"name": "Электротехники.", "group_id": cabinets_id},
        headers=headers,
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Электротехники"
    assert updated.json()["group_id"] == cabinets_id
    # Редактирование группы.
    renamed_group = await client.patch(
        f"{API_PREFIX}/auditorium-groups/{group_id}",
        json={"name": "Лаборатории и мастерские."},
        headers=headers,
    )
    assert renamed_group.status_code == 200, renamed_group.text
    assert renamed_group.json()["name"] == "Лаборатории и мастерские"
    # Удаление пустой группы не затрагивает аудиторию, перенесённую в другую группу.
    deleted_group = await client.delete(
        f"{API_PREFIX}/auditorium-groups/{group_id}", headers=headers
    )
    assert deleted_group.status_code == 204, deleted_group.text
    remaining = await client.get(
        f"{API_PREFIX}/auditoriums", params={"plan_id": plan_id}, headers=headers
    )
    assert any(item["id"] == auditorium["id"] for item in remaining.json()["items"])
    # Удаление аудитории.
    deleted_auditorium = await client.delete(
        f"{API_PREFIX}/auditoriums/{auditorium['id']}", headers=headers
    )
    assert deleted_auditorium.status_code == 204, deleted_auditorium.text
