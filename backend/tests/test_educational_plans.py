"""Тесты учебных планов: импорт, справочники и права доступа."""

from __future__ import annotations

from datetime import UTC, datetime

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
      <disc index="ОП.01" name="Русский язык" o_maxN="84" itogo_oN="78" itogo_teory="42"
            Cmptns="1&amp;2&amp;10">
        <semesters_info>
          <semester num="2" itogo="44" lect="30" pr="14" att="6">
            <control ID="2" complete="1" />
          </semester>
          <semester num="1" itogo="34" lect="12" pr="22" att="6">
            <control ID="1" complete="1" />
          </semester>
        </semesters_info>
      </disc>
      <disc index="ОП.02" name="Вторая дисциплина" o_maxN="1" Cmptns="1" />
    </block>
    <block code="3001" index="ПМ.01" name="Модуль 1">
      <practice index="УП.01.01" name="Настройка сетевой инфраструктуры" o_maxN="72"
                Cmptns="1&amp;10">
        <semesters_info>
          <semester num="1" ex_type="на чел." lead_type="на подгр." />
          <semester num="4" hours="72" weeks="2" CWE="12" ex_type="на чел.">
            <control ID="3" complete="1" />
          </semester>
        </semesters_info>
      </practice>
      <practice index="УП.01.02" name="Вторая практика" o_maxN="1" Cmptns="1" />
    </block>
    <block code="13" index="НО" name="Начальное общее образование" />
    <block code="11" type="1" name="Государственная итоговая аттестация">
      <disc index="ГИА.01" name="Государственная итоговая аттестация" o_maxN="1" Cmptns="1" />
      <practice index="ГИА.П" name="ГИА практика" o_maxN="1" Cmptns="1" />
    </block>
    <block code="1" type="1" name="ВСЕГО ПО ДИСЦИПЛИНАМ И МДК">
      <disc index="ИТОГ" name="Сводная строка" o_maxN="1" Cmptns="1" />
      <practice index="ИТОГ.П" name="Сводная практика" o_maxN="1" Cmptns="1" />
    </block>
  </Plan>
  <Competences>
    <item code="1" index="ОК 1" name="Выбирать способы решения задач" />
    <item code="2" index="ОК 2" name="Работать с информацией" />
    <item code="10" index="ОК 10" name="Работать в команде" />
  </Competences>
</Document>
"""

FILE_NAME = "000группа 956_название.osf"


def _assert_changed_at_from_server(value: str) -> None:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    assert abs((datetime.now(UTC) - parsed).total_seconds()) < 30


async def _import(
    client: AsyncClient,
    token: str,
    xml: str = PLAN_XML,
    file_name: str = FILE_NAME,
    group: str | None = None,
    confirm_update: bool = False,
) -> object:
    data: dict[str, str] = {}
    if group:
        data["group"] = group
    if confirm_update:
        data["confirm_update"] = "true"
    return await client.post(
        f"{API_PREFIX}/educational-plans/import",
        files={"file": (file_name, xml.encode("utf-8"), "application/xml")},
        data=data or None,
        headers=auth_headers(token),
    )


async def test_import_plan_creates_all_tables(client: AsyncClient, admin_token: str) -> None:
    response = await _import(client, admin_token)
    assert response.status_code == 201, response.text
    plan = response.json()
    assert plan["group_name"] == "956"
    assert plan["file_name"] == FILE_NAME
    assert plan["fgos_version"] == "4"
    assert plan["document_type"] == "спо"
    assert plan["program_kind"] == "специальность"
    assert plan["ed_form"] == "очная"
    assert plan["year_begin"] == 2026
    assert plan["fgos_number"] == "519"
    assert plan["ratif_number"] == "4"
    assert plan["fgos_date"].startswith("2023-07-10")
    assert plan["ratif_date"].startswith("2026-05-25")
    assert plan["ratif_name"] == "ЦМК"
    _assert_changed_at_from_server(plan["changed_at"])


async def test_import_plan_cleans_ratif_name(client: AsyncClient, admin_token: str) -> None:
    """Слова приписки «План одобрен на заседании» не попадают в ratif_name."""
    xml = PLAN_XML.replace(
        'WhoRatif="ЦМК"',
        'WhoRatif="План одобрен на заседании Педагогического Совета"',
    )
    response = await _import(client, admin_token, xml=xml, file_name="000группа 957_название.osf")
    assert response.status_code == 201, response.text
    plan = response.json()
    assert plan["ratif_name"] == "Педагогического Совета"

    plan_id = plan["id"]
    headers = auth_headers(admin_token)

    sections = await client.get(
        f"{API_PREFIX}/plan-sections", params={"plan_id": plan_id}, headers=headers
    )
    assert sections.status_code == 200
    # Блоки 1 и 11 игнорируются вместе с их дисциплинами и практиками.
    assert [(item["number"], item["group_code"]) for item in sections.json()["items"]] == [
        (2, None),
        (3001, 2),
        (13, 2),
    ]

    disciplines = await client.get(
        f"{API_PREFIX}/disciplines", params={"plan_id": plan_id}, headers=headers
    )
    assert disciplines.status_code == 200
    assert [item["name"] for item in disciplines.json()["items"]] == [
        "Русский язык",
        "Вторая дисциплина",
    ]
    discipline = disciplines.json()["items"][0]
    assert discipline["index"] == "ОП.01"
    assert discipline["total_hours"] == 84
    assert discipline["section_id"] == sections.json()["items"][0]["id"]

    semesters = await client.get(
        f"{API_PREFIX}/discipline-semesters",
        params={"discipline_id": discipline["id"]},
        headers=headers,
    )
    assert semesters.status_code == 200
    assert [item["number"] for item in semesters.json()["items"]] == [1, 2]
    assert semesters.json()["items"][0]["total_hours"] == 34

    controls = await client.get(
        f"{API_PREFIX}/discipline-controls",
        params={"discipline_id": discipline["id"]},
        headers=headers,
    )
    assert controls.status_code == 200
    assert [(item["control_type"], item["type_name"]) for item in controls.json()["items"]] == [
        (1, "Экзамен"),
        (2, "Зачет"),
    ]

    competencies = await client.get(
        f"{API_PREFIX}/competencies", params={"plan_id": plan_id}, headers=headers
    )
    assert competencies.status_code == 200
    competency_items = competencies.json()["items"]
    assert [item["code"] for item in competency_items] == [1, 2, 10]
    assert [item["index"] for item in competency_items] == ["ОК 1", "ОК 2", "ОК 10"]
    id_by_code = {item["code"]: item["id"] for item in competency_items}

    links = await client.get(
        f"{API_PREFIX}/discipline-competencies",
        params={"discipline_id": discipline["id"]},
        headers=headers,
    )
    assert links.status_code == 200
    assert [item["competency_id"] for item in links.json()["items"]] == [
        id_by_code[1],
        id_by_code[2],
        id_by_code[10],
    ]

    practices = await client.get(
        f"{API_PREFIX}/practices", params={"plan_id": plan_id}, headers=headers
    )
    assert practices.status_code == 200
    assert [item["name"] for item in practices.json()["items"]] == [
        "Настройка сетевой инфраструктуры",
        "Вторая практика",
    ]
    practice = practices.json()["items"][0]
    assert practice["total_hours"] == 72

    practice_semesters = await client.get(
        f"{API_PREFIX}/practice-semesters",
        params={"practice_id": practice["id"]},
        headers=headers,
    )
    assert practice_semesters.status_code == 200
    assert len(practice_semesters.json()["items"]) == 1
    assert practice_semesters.json()["items"][0]["hours"] == 72

    practice_links = await client.get(
        f"{API_PREFIX}/practice-competencies",
        params={"practice_id": practice["id"]},
        headers=headers,
    )
    assert practice_links.status_code == 200
    assert [item["competency_id"] for item in practice_links.json()["items"]] == [
        id_by_code[1],
        id_by_code[10],
    ]


async def test_competencies_are_sorted_by_index_not_code(
    client: AsyncClient, admin_token: str
) -> None:
    xml = PLAN_XML.replace('code="1" index="ОК 1"', 'code="1" index="ОК 10"').replace(
        'code="10" index="ОК 10"', 'code="10" index="ОК 1"'
    )
    created = await _import(client, admin_token, xml)
    assert created.status_code == 201, created.text
    plan_id = created.json()["id"]
    headers = auth_headers(admin_token)

    competencies = await client.get(
        f"{API_PREFIX}/competencies", params={"plan_id": plan_id}, headers=headers
    )
    assert competencies.status_code == 200
    items = competencies.json()["items"]
    assert [(item["code"], item["index"]) for item in items] == [
        (10, "ОК 1"),
        (2, "ОК 2"),
        (1, "ОК 10"),
    ]
    id_by_code = {item["code"]: item["id"] for item in items}

    second_page = await client.get(
        f"{API_PREFIX}/competencies",
        params={"plan_id": plan_id, "skip": 2, "limit": 2},
        headers=headers,
    )
    assert second_page.status_code == 200
    assert [item["index"] for item in second_page.json()["items"]] == ["ОК 10"]

    disciplines = await client.get(
        f"{API_PREFIX}/disciplines", params={"plan_id": plan_id}, headers=headers
    )
    discipline_id = disciplines.json()["items"][0]["id"]
    links = await client.get(
        f"{API_PREFIX}/discipline-competencies",
        params={"discipline_id": discipline_id},
        headers=headers,
    )
    assert links.status_code == 200
    assert [item["competency_id"] for item in links.json()["items"]] == [
        id_by_code[10],
        id_by_code[2],
        id_by_code[1],
    ]

    practices = await client.get(
        f"{API_PREFIX}/practices", params={"plan_id": plan_id}, headers=headers
    )
    practice_id = practices.json()["items"][0]["id"]
    practice_links = await client.get(
        f"{API_PREFIX}/practice-competencies",
        params={"practice_id": practice_id},
        headers=headers,
    )
    assert practice_links.status_code == 200
    assert [item["competency_id"] for item in practice_links.json()["items"]] == [
        id_by_code[10],
        id_by_code[1],
    ]


async def test_import_competency_index_without_trailing_dot(
    client: AsyncClient, admin_token: str
) -> None:
    xml = (
        PLAN_XML.replace('index="ОК 1"', 'index="ОК 1."')
        .replace('index="ОК 2"', 'index="ОК 2. "')
        .replace('index="ОК 10"', 'index="ОК 10.."')
    )
    created = await _import(client, admin_token, xml)
    assert created.status_code == 201, created.text

    competencies = await client.get(
        f"{API_PREFIX}/competencies",
        params={"plan_id": created.json()["id"]},
        headers=auth_headers(admin_token),
    )
    assert competencies.status_code == 200
    assert [item["index"] for item in competencies.json()["items"]] == [
        "ОК 1",
        "ОК 2",
        "ОК 10",
    ]


async def test_import_cleans_trailing_non_letters_in_competency_names(
    client: AsyncClient, admin_token: str
) -> None:
    xml = (
        PLAN_XML.replace(
            'name="Выбирать способы решения задач"',
            'name="Выбирать способы решения задач.;"',
        )
        .replace('name="Работать с информацией"', 'name="Работать с информацией - "')
        .replace('name="Работать в команде"', 'name="Работать в команде 2"')
    )
    created = await _import(client, admin_token, xml)
    assert created.status_code == 201, created.text

    competencies = await client.get(
        f"{API_PREFIX}/competencies",
        params={"plan_id": created.json()["id"]},
        headers=auth_headers(admin_token),
    )
    assert competencies.status_code == 200
    names_by_code = {item["code"]: item["name"] for item in competencies.json()["items"]}
    assert names_by_code == {
        1: "Выбирать способы решения задач",
        2: "Работать с информацией",
        10: "Работать в команде",
    }


async def test_manual_competency_name_is_cleaned(client: AsyncClient, admin_token: str) -> None:
    created = await _import(client, admin_token)
    assert created.status_code == 201, created.text
    plan_id = created.json()["id"]
    headers = auth_headers(admin_token)

    competencies = await client.get(
        f"{API_PREFIX}/competencies", params={"plan_id": plan_id}, headers=headers
    )
    competency_id = competencies.json()["items"][0]["id"]
    patched = await client.patch(
        f"{API_PREFIX}/competencies/{competency_id}",
        json={"name": "Изменённая компетенция!!! -"},
        headers=headers,
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["name"] == "Изменённая компетенция"

    new_competency = await client.post(
        f"{API_PREFIX}/competencies",
        json={
            "plan_id": plan_id,
            "code": 99,
            "index": "ОК 99",
            "name": "Новая компетенция.;",
        },
        headers=headers,
    )
    assert new_competency.status_code == 201, new_competency.text
    assert new_competency.json()["name"] == "Новая компетенция"


async def test_manual_section_is_appended_after_imported_sections(
    client: AsyncClient, admin_token: str
) -> None:
    created = await _import(client, admin_token)
    assert created.status_code == 201
    plan_id = created.json()["id"]
    headers = auth_headers(admin_token)
    added = await client.post(
        f"{API_PREFIX}/plan-sections",
        json={
            "plan_id": plan_id,
            "number": 4,
            "name": "Добавленный раздел",
            "code": "ДР",
            "group_code": 2,
        },
        headers=headers,
    )
    assert added.status_code == 201, added.text
    sections = await client.get(
        f"{API_PREFIX}/plan-sections", params={"plan_id": plan_id}, headers=headers
    )
    assert sections.status_code == 200
    assert [item["number"] for item in sections.json()["items"]] == [2, 3001, 13, 4]


async def test_import_validates_version_group_and_required_fields(
    client: AsyncClient, admin_token: str
) -> None:
    unsupported = await _import(client, admin_token, PLAN_XML.replace('OST="4"', 'OST="3,5"'))
    assert unsupported.status_code == 422
    assert "не поддерживается" in unsupported.json()["detail"]

    no_group = await _import(client, admin_token, PLAN_XML, "956_testing.osf")
    assert no_group.status_code == 422
    assert "группа" in no_group.json()["detail"]

    missing = await _import(client, admin_token, PLAN_XML.replace('spec_shifr="09.02.06"', ""))
    assert missing.status_code == 422
    assert "spec_shifr" in missing.json()["detail"]


async def test_import_ignores_file_dates_and_uses_server_time(
    client: AsyncClient, admin_token: str
) -> None:
    xml = PLAN_XML.replace(' LastWrite="16.06.2026 16:52:13"', "")
    response = await _import(client, admin_token, xml, "000группа 957_название.osf")
    assert response.status_code == 201, response.text
    _assert_changed_at_from_server(response.json()["changed_at"])


async def test_import_variative_part_rules(client: AsyncClient, admin_token: str) -> None:
    """max_Var: равен o_maxN — дисциплина вариативная, меньше или нет — обязательная."""
    professional_block = (
        '    <block code="9" index="ОПЦ" name="Общепрофессиональный цикл">\n'
        '      <disc index="ОПЦ.01" name="Вариативная дисциплина" o_maxN="100" '
        'max_Var="100" Cmptns="1" />\n'
        '      <disc index="ОПЦ.02" name="Частично вариативная" o_maxN="100" '
        'max_Var="40" Cmptns="2" />\n'
        '      <disc index="ОПЦ.03" name="Без вариативной части" o_maxN="60" Cmptns="10" />\n'
        "    </block>\n"
        '    <block code="3002" index="ПМ.02" name="Модуль 2">\n'
        '      <disc index="ПМ.02.01" name="Дисциплина модуля" o_maxN="50" max_Var="50" '
        'Cmptns="1" />\n'
        "    </block>\n"
    )
    xml = PLAN_XML.replace("  </Plan>", professional_block + "  </Plan>")
    response = await _import(client, admin_token, xml)
    assert response.status_code == 201, response.text
    plan_id = response.json()["id"]
    disciplines = await client.get(
        f"{API_PREFIX}/disciplines",
        params={"plan_id": plan_id, "limit": 100},
        headers=auth_headers(admin_token),
    )
    assert disciplines.status_code == 200
    by_name = {item["name"]: item for item in disciplines.json()["items"]}
    optional = by_name["Вариативная дисциплина"]
    assert optional["variative_hours"] == 100
    assert optional["is_variative"] is True
    partial = by_name["Частично вариативная"]
    assert partial["variative_hours"] == 40
    assert partial["is_variative"] is False
    mandatory = by_name["Без вариативной части"]
    assert mandatory["variative_hours"] is None
    assert mandatory["is_variative"] is False
    # Подраздел ПП без собственного кода базового раздела — тоже с вариативной частью.
    module = by_name["Дисциплина модуля"]
    assert module["variative_hours"] == 50
    assert module["is_variative"] is True


async def test_import_rejects_variative_outside_professional_training(
    client: AsyncClient, admin_token: str
) -> None:
    """max_Var нельзя задавать дисциплинам вне «ПРОФЕССИОНАЛЬНОЙ ПОДГОТОВКИ»."""
    xml = PLAN_XML.replace(
        '<disc index="ОП.02" name="Вторая дисциплина" o_maxN="1" Cmptns="1" />',
        '<disc index="ОП.02" name="Вторая дисциплина" o_maxN="1" max_Var="1" Cmptns="1" />',
    )
    response = await _import(client, admin_token, xml)
    assert response.status_code == 422
    assert "ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА" in response.json()["detail"]


async def test_discipline_variative_part_allowed_only_in_professional_training(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    imported = await _import(client, admin_token)
    assert imported.status_code == 201, imported.text
    plan_id = imported.json()["id"]

    general = await client.post(
        f"{API_PREFIX}/plan-sections",
        json={
            "plan_id": plan_id,
            "number": 300,
            "name": "Общий раздел",
            "code": "ОР",
            "group_code": 2,
        },
        headers=headers,
    )
    assert general.status_code == 201, general.text
    professional = await client.post(
        f"{API_PREFIX}/plan-sections",
        json={
            "plan_id": plan_id,
            "number": 301,
            "name": "Профессиональный цикл",
            "code": "ПЦ",
            "group_code": 5,
        },
        headers=headers,
    )
    assert professional.status_code == 201, professional.text

    denied = await client.post(
        f"{API_PREFIX}/disciplines",
        json={
            "plan_id": plan_id,
            "section_id": general.json()["id"],
            "name": "Обязательная дисциплина",
            "total_hours": 72,
            "variative_hours": 72,
        },
        headers=headers,
    )
    assert denied.status_code == 422
    assert "ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА" in denied.json()["detail"]

    allowed = await client.post(
        f"{API_PREFIX}/disciplines",
        json={
            "plan_id": plan_id,
            "section_id": professional.json()["id"],
            "name": "Вариативная дисциплина",
            "total_hours": 72,
            "variative_hours": 40,
        },
        headers=headers,
    )
    assert allowed.status_code == 201, allowed.text
    assert allowed.json()["variative_hours"] == 40
    assert allowed.json()["is_variative"] is False

    # Вариативная часть равна всем часам — дисциплина вариативная.
    made_variative = await client.patch(
        f"{API_PREFIX}/disciplines/{allowed.json()['id']}",
        json={"variative_hours": 72},
        headers=headers,
    )
    assert made_variative.status_code == 200
    assert made_variative.json()["is_variative"] is True

    # Перенос дисциплины с вариативной частью в раздел вне ПП запрещён.
    moved = await client.patch(
        f"{API_PREFIX}/disciplines/{allowed.json()['id']}",
        json={"section_id": general.json()["id"]},
        headers=headers,
    )
    assert moved.status_code == 422
    assert "ПРОФЕССИОНАЛЬНАЯ ПОДГОТОВКА" in moved.json()["detail"]


async def test_reimport_updates_existing_plan_and_adds_missing_items(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    first = await _import(client, admin_token)
    assert first.status_code == 201, first.text
    first_plan = first.json()

    initial_disciplines = await client.get(
        f"{API_PREFIX}/disciplines",
        params={"plan_id": first_plan["id"], "limit": 100},
        headers=headers,
    )
    initial_items = initial_disciplines.json()["items"]
    initial_id_by_index = {item["index"]: item["id"] for item in initial_items}

    added = await client.post(
        f"{API_PREFIX}/plan-sections",
        json={
            "plan_id": first_plan["id"],
            "number": 4,
            "name": "Добавленный раздел",
            "code": "ДР",
            "group_code": 2,
        },
        headers=headers,
    )
    assert added.status_code == 201, added.text

    updated_xml = PLAN_XML.replace(
        'name="Русский язык"', 'name="Русский язык и литература"'
    ).replace(
        '<disc index="ОП.02" name="Вторая дисциплина" o_maxN="1" Cmptns="1" />',
        '<disc index="ОП.02" name="Вторая дисциплина" o_maxN="1" Cmptns="1" />\n'
        '      <disc index="ОП.03" name="Новая дисциплина" o_maxN="2" Cmptns="2" />',
    )

    confirmation = await _import(client, admin_token, updated_xml, "000группа 956_обновлённый.osf")
    assert confirmation.status_code == 409, confirmation.text
    assert confirmation.json()["detail"] == "Требуется подтверждение обновления учебного плана"

    second = await _import(
        client,
        admin_token,
        updated_xml,
        "000группа 956_обновлённый.osf",
        confirm_update=True,
    )
    assert second.status_code == 201, second.text
    updated_plan = second.json()

    assert updated_plan["id"] == first_plan["id"]
    assert updated_plan["uploaded_at"] == first_plan["uploaded_at"]
    assert updated_plan["file_name"] == "000группа 956_обновлённый.osf"

    disciplines = await client.get(
        f"{API_PREFIX}/disciplines",
        params={"plan_id": updated_plan["id"], "limit": 100},
        headers=headers,
    )
    assert disciplines.status_code == 200
    items = disciplines.json()["items"]
    assert disciplines.json()["total"] == 3
    assert [item["name"] for item in items] == [
        "Русский язык и литература",
        "Вторая дисциплина",
        "Новая дисциплина",
    ]
    id_by_index = {item["index"]: item["id"] for item in items}
    assert id_by_index["ОП.01"] == initial_id_by_index["ОП.01"]
    assert id_by_index["ОП.02"] == initial_id_by_index["ОП.02"]

    sections = await client.get(
        f"{API_PREFIX}/plan-sections", params={"plan_id": updated_plan["id"]}, headers=headers
    )
    assert sections.status_code == 200
    assert [item["number"] for item in sections.json()["items"]] == [2, 3001, 13, 4]

    plans = await client.get(f"{API_PREFIX}/educational-plans", headers=headers)
    assert plans.json()["total"] == 1
    assert plans.json()["items"][0]["id"] == updated_plan["id"]

    repeated = await _import(client, admin_token, updated_xml, "000группа 956_третий.osf")
    assert repeated.status_code == 409, repeated.text


async def test_reimport_with_other_year_creates_separate_plan(
    client: AsyncClient, admin_token: str
) -> None:
    first = await _import(client, admin_token)
    assert first.status_code == 201, first.text

    other_year = PLAN_XML.replace('year_begin="2026"', 'year_begin="2027"')
    second = await _import(client, admin_token, other_year, "000группа 956_2027.osf")
    assert second.status_code == 201, second.text
    assert second.json()["id"] != first.json()["id"]

    plans = await client.get(f"{API_PREFIX}/educational-plans", headers=auth_headers(admin_token))
    assert plans.json()["total"] == 2


async def test_list_plans_filters_by_year_and_exposes_available_years(
    client: AsyncClient, admin_token: str
) -> None:
    first = await _import(client, admin_token)
    assert first.status_code == 201, first.text
    other_year = PLAN_XML.replace('year_begin="2026"', 'year_begin="2027"')
    second = await _import(client, admin_token, other_year, "000группа 956_2027.osf")
    assert second.status_code == 201, second.text
    headers = auth_headers(admin_token)
    years = await client.get(f"{API_PREFIX}/educational-plans/years", headers=headers)
    assert years.status_code == 200, years.text
    assert years.json() == [2027, 2026]
    filtered = await client.get(
        f"{API_PREFIX}/educational-plans", params={"year_begin": 2027}, headers=headers
    )
    assert filtered.status_code == 200, filtered.text
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["id"] == second.json()["id"]


async def test_base_sections_seeded_and_editable(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    response = await client.get(f"{API_PREFIX}/base-sections", headers=headers)
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [2, 13, 14, 17, 3, 4, 44, 5, 6, 7, 9, 10]
    sections = {item["id"]: item for item in response.json()}
    assert sections[2]["code"] == "ОП"
    assert sections[3]["parent_id"] == 17
    assert sections[10]["parent_id"] == 5

    updated = await client.patch(
        f"{API_PREFIX}/base-sections/3",
        json={"name": "Базовые учебные дисциплины"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Базовые учебные дисциплины"


async def test_import_normalizes_npo_plan_to_spo(client: AsyncClient, admin_token: str) -> None:
    npo_xml = (
        PLAN_XML.replace('type="РУП СПО"', 'type="РУП НПО"')
        .replace('spec_shifr="09.02.06"', 'spec_shifr="43.01.09"')
        .replace(
            'spec_name="Сетевое и системное администрирование"',
            'spec_name="Повар, кондитер"',
        )
    )
    response = await _import(client, admin_token, xml=npo_xml)
    assert response.status_code == 201, response.text
    plan = response.json()
    assert plan["document_type"] == "спо"
    assert plan["program_kind"] == "профессия"


async def test_manual_plan_level_and_program_kind_are_stored(
    client: AsyncClient, admin_token: str
) -> None:
    headers = auth_headers(admin_token)
    created = await client.post(
        f"{API_PREFIX}/educational-plans",
        json={
            "file_name": "ручной-план.osf",
            "spec_code": "09.02.06",
            "spec_name": "Сетевое и системное администрирование",
            "document_type": "нпо",
            "program_kind": "профессия",
            "ed_form": "очная",
            "year_begin": 2026,
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    plan = created.json()
    assert plan["document_type"] == "спо"
    # Вид программы задаётся явно, а не вычисляется по коду специальности.
    assert plan["program_kind"] == "профессия"

    patched = await client.patch(
        f"{API_PREFIX}/educational-plans/{plan['id']}",
        json={"document_type": "нпо", "program_kind": "специальность"},
        headers=headers,
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["document_type"] == "спо"
    assert patched.json()["program_kind"] == "специальность"


async def test_editing_and_deleting_plan(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    created = await _import(client, admin_token)
    assert created.status_code == 201
    plan_id = created.json()["id"]

    patched = await client.patch(
        f"{API_PREFIX}/educational-plans/{plan_id}",
        json={"group_name": "957", "ratif_number": "5", "ratif_name": "Педагогического Совета"},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["group_name"] == "957"
    assert patched.json()["ratif_number"] == "5"
    assert patched.json()["ratif_name"] == "Педагогического Совета"

    listed = await client.get(
        f"{API_PREFIX}/educational-plans", params={"group_name": "957"}, headers=headers
    )
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    deleted = await client.delete(f"{API_PREFIX}/educational-plans/{plan_id}", headers=headers)
    assert deleted.status_code == 204
    missing = await client.get(f"{API_PREFIX}/educational-plans/{plan_id}", headers=headers)
    assert missing.status_code == 404


async def test_permissions_for_plan_tables(client: AsyncClient, admin_token: str) -> None:
    headers = auth_headers(admin_token)
    roles = await client.get(f"{API_PREFIX}/roles", headers=headers)
    manager_role = next(role for role in roles.json() if role["code"] == "manager")
    user_role = next(role for role in roles.json() if role["code"] == "user")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "planner",
            "email": "planner@example.com",
            "last_name": "Планировщик",
            "first_name": "Планировщик",
            "password": "secure-pass-123",
            "role_id": manager_role["id"],
        },
        headers=headers,
    )
    assert created.status_code == 201
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "planner", "password": "secure-pass-123"},
    )
    assert login.status_code == 200
    manager_headers = auth_headers(login.json()["access_token"])
    # Базовые разделы — отдельное право (base_sections:manage): менеджеру недоступны.
    denied_base_sections = await client.get(f"{API_PREFIX}/base-sections", headers=manager_headers)
    assert denied_base_sections.status_code == 403
    forbidden = await client.get(f"{API_PREFIX}/educational-plans", headers=manager_headers)
    assert forbidden.status_code == 200

    created_user = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "viewer",
            "email": "viewer@example.com",
            "last_name": "Наблюдатель",
            "first_name": "Наблюдатель",
            "password": "secure-pass-123",
            "role_id": user_role["id"],
        },
        headers=headers,
    )
    assert created_user.status_code == 201
    assert user_role["permissions"] == ["plans:read"]
    login_user = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "viewer", "password": "secure-pass-123"},
    )
    assert login_user.status_code == 200
    viewer_headers = auth_headers(login_user.json()["access_token"])

    # Роль «Пользователь» видит только список учебных планов.
    allowed = await client.get(f"{API_PREFIX}/educational-plans", headers=viewer_headers)
    assert allowed.status_code == 200

    denied_sections = await client.get(f"{API_PREFIX}/base-sections", headers=viewer_headers)
    assert denied_sections.status_code == 403

    denied_import = await client.post(
        f"{API_PREFIX}/educational-plans/import",
        files={"file": ("plan.osf", b"<Document />", "application/xml")},
        headers=viewer_headers,
    )
    assert denied_import.status_code == 403
