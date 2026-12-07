"""Проверка даты изменения плана при ручных изменениях дочерних записей."""

from __future__ import annotations

from datetime import datetime

from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers


async def _create_plan(client: AsyncClient, token: str, spec_code: str) -> str:
    response = await client.post(
        f"{API_PREFIX}/educational-plans",
        json={
            "file_name": "manual.osf",
            "group_name": "956",
            "spec_code": spec_code,
            "spec_name": "Сетевое и системное администрирование",
            "document_type": "спо",
            "ed_form": "очная",
            "year_begin": 2026,
            "changed_at": "2020-01-01T00:00:00Z",
        },
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    plan_id: str = response.json()["id"]
    return plan_id


async def _changed_at(client: AsyncClient, token: str, plan_id: str) -> datetime:
    response = await client.get(
        f"{API_PREFIX}/educational-plans/{plan_id}", headers=auth_headers(token)
    )
    assert response.status_code == 200, response.text
    value: str | None = response.json()["changed_at"]
    assert value is not None
    return datetime.fromisoformat(value)


async def _assert_touched(
    client: AsyncClient, token: str, plan_id: str, previous: datetime
) -> datetime:
    current = await _changed_at(client, token, plan_id)
    assert current > previous
    return current


async def test_manual_child_mutations_touch_plan_changed_at(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    plan_id = await _create_plan(client, admin_token, "99.01.01")
    changed = await _changed_at(client, admin_token, plan_id)
    assert changed.year == 2020
    response = await client.post(
        f"{API_PREFIX}/plan-sections",
        json={"plan_id": plan_id, "number": 1, "name": "Раздел", "code": "ПМ.01"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    section_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/competencies",
        json={"plan_id": plan_id, "code": 1, "index": "ОК 1", "name": "Компетенция"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    competency_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/disciplines",
        json={
            "plan_id": plan_id,
            "section_id": section_id,
            "index": "ОП.01",
            "name": "Дисциплина",
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    discipline_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/discipline-semesters",
        json={"discipline_id": discipline_id, "number": 1},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    discipline_semester_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/discipline-controls",
        json={
            "discipline_id": discipline_id,
            "semester_id": discipline_semester_id,
            "control_type": 1,
        },
        headers=headers,
    )
    assert response.status_code == 201, response.text
    control_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/discipline-competencies",
        json={"discipline_id": discipline_id, "competency_id": competency_id},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    discipline_link_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/practices",
        json={"plan_id": plan_id, "section_id": section_id, "name": "Практика"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    practice_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/practice-semesters",
        json={"practice_id": practice_id, "number": 1},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    practice_semester_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.post(
        f"{API_PREFIX}/practice-competencies",
        json={"practice_id": practice_id, "competency_id": competency_id},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    practice_link_id: str = response.json()["id"]
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/plan-sections/{section_id}",
        json={"name": "Изменённый раздел"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/competencies/{competency_id}",
        json={"name": "Изменённая компетенция"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/disciplines/{discipline_id}",
        json={"name": "Изменённая дисциплина"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/discipline-semesters/{discipline_semester_id}",
        json={"number": 2},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/discipline-controls/{control_id}",
        json={"control_type": 2},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/discipline-competencies/{discipline_link_id}",
        json={"competency_id": competency_id},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/practices/{practice_id}",
        json={"name": "Изменённая практика"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/practice-semesters/{practice_semester_id}",
        json={"number": 2},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    response = await client.patch(
        f"{API_PREFIX}/practice-competencies/{practice_link_id}",
        json={"competency_id": competency_id},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    changed = await _assert_touched(client, admin_token, plan_id, changed)
    for path in (
        f"/practice-competencies/{practice_link_id}",
        f"/practice-semesters/{practice_semester_id}",
        f"/practices/{practice_id}",
        f"/discipline-competencies/{discipline_link_id}",
        f"/discipline-controls/{control_id}",
        f"/discipline-semesters/{discipline_semester_id}",
        f"/disciplines/{discipline_id}",
        f"/competencies/{competency_id}",
        f"/plan-sections/{section_id}",
    ):
        response = await client.delete(f"{API_PREFIX}{path}", headers=headers)
        assert response.status_code == 204, response.text
        changed = await _assert_touched(client, admin_token, plan_id, changed)


async def test_base_section_mutations_do_not_touch_plan(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    plan_id = await _create_plan(client, admin_token, "99.01.02")
    before = await _changed_at(client, admin_token, plan_id)
    response = await client.post(
        f"{API_PREFIX}/base-sections",
        json={"id": 9999, "name": "Справочник", "code": "СП"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    response = await client.patch(
        f"{API_PREFIX}/base-sections/9999",
        json={"name": "Изменённый справочник"},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    response = await client.delete(f"{API_PREFIX}/base-sections/9999", headers=headers)
    assert response.status_code == 204, response.text
    assert await _changed_at(client, admin_token, plan_id) == before
