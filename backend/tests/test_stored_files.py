"""Сохранение и скачивание файлов учебного плана."""

from __future__ import annotations

from pathlib import Path

import pytest
from app.storage import LocalFileStorage
from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers
from tests.test_educational_plans import FILE_NAME, PLAN_XML, _import

MANUAL_PLAN = {
    "file_name": "manual.osf",
    "group_name": "956",
    "spec_code": "09.02.06",
    "spec_name": "Сетевое и системное администрирование",
    "document_type": "спо",
    "ed_form": "очная",
    "year_begin": 2026,
}


async def test_import_saves_file_and_download_returns_original_bytes(
    client: AsyncClient, admin_token: str, file_storage: LocalFileStorage
) -> None:
    # В хранилище уже есть файл базового шаблона из сидов.
    seeded_files = len(list(file_storage.root.iterdir()))
    response = await _import(client, admin_token)
    assert response.status_code == 201, response.text
    plan = response.json()
    assert plan["file_id"] is not None
    assert len(list(file_storage.root.iterdir())) == seeded_files + 1

    download = await client.get(
        f"{API_PREFIX}/educational-plans/{plan['id']}/file", headers=auth_headers(admin_token)
    )
    assert download.status_code == 200
    assert download.content == PLAN_XML.encode("utf-8")
    assert download.headers["content-type"].startswith("application/xml")
    assert "filename*=utf-8''" in download.headers["content-disposition"]


async def test_reimport_replaces_saved_file(
    client: AsyncClient, admin_token: str, file_storage: LocalFileStorage
) -> None:
    first = await _import(client, admin_token)
    assert first.status_code == 201, first.text
    plan_id = first.json()["id"]
    seeded_files = len(list(file_storage.root.iterdir()))

    changed_xml = PLAN_XML.replace("Русский язык", "Русский язык и литература")
    second = await _import(client, admin_token, xml=changed_xml, confirm_update=True)
    assert second.status_code == 201, second.text
    assert second.json()["id"] == plan_id
    assert second.json()["file_id"] != first.json()["file_id"]
    assert len(list(file_storage.root.iterdir())) == seeded_files

    download = await client.get(
        f"{API_PREFIX}/educational-plans/{plan_id}/file", headers=auth_headers(admin_token)
    )
    assert download.status_code == 200
    assert "Русский язык и литература" in download.content.decode("utf-8")


async def test_download_plan_without_file_returns_404(
    client: AsyncClient, admin_token: str
) -> None:
    created = await client.post(
        f"{API_PREFIX}/educational-plans", json=MANUAL_PLAN, headers=auth_headers(admin_token)
    )
    assert created.status_code == 201, created.text

    download = await client.get(
        f"{API_PREFIX}/educational-plans/{created.json()['id']}/file",
        headers=auth_headers(admin_token),
    )
    assert download.status_code == 404
    assert download.json()["detail"] == "Файл учебного плана не найден"


async def test_download_requires_authentication(client: AsyncClient, admin_token: str) -> None:
    response = await _import(client, admin_token)
    assert response.status_code == 201, response.text

    download = await client.get(f"{API_PREFIX}/educational-plans/{response.json()['id']}/file")
    assert download.status_code == 401


async def test_deleting_plan_removes_saved_file(
    client: AsyncClient, admin_token: str, file_storage: LocalFileStorage
) -> None:
    response = await _import(client, admin_token)
    assert response.status_code == 201, response.text

    files_after_import = {path.name for path in file_storage.root.iterdir()}

    deleted = await client.delete(
        f"{API_PREFIX}/educational-plans/{response.json()['id']}",
        headers=auth_headers(admin_token),
    )
    assert deleted.status_code == 204
    files_after_delete = {path.name for path in file_storage.root.iterdir()}
    # Файл удалённого плана убран из хранилища; остались файлы сидов и шаблонов.
    assert files_after_delete < files_after_import
    assert len(files_after_delete) >= 1


async def test_local_file_storage_saves_reads_and_deletes(tmp_path: Path) -> None:
    storage = LocalFileStorage(tmp_path / "nested")
    key = await storage.save("содержимое".encode(), ".osf")
    assert key.endswith(".osf")
    assert await storage.read(key) == "содержимое".encode()

    await storage.delete(key)
    with pytest.raises(FileNotFoundError):
        await storage.read(key)

    with pytest.raises(ValueError, match="Некорректный ключ файла"):
        await storage.read("../outside.osf")


async def test_import_rejects_empty_file_without_saving(
    client: AsyncClient, admin_token: str, file_storage: LocalFileStorage
) -> None:
    seeded_files = sorted(file_storage.root.iterdir())
    response = await client.post(
        f"{API_PREFIX}/educational-plans/import",
        files={"file": (FILE_NAME, b"", "application/xml")},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 422
    # Новых файлов в хранилище не появляется.
    assert sorted(file_storage.root.iterdir()) == seeded_files
