"""Тесты страницы настроек ИИ: чтение, изменение, права и список моделей."""

from __future__ import annotations

import pytest
from app.services.ai_client import AiRequestError
from httpx import AsyncClient

from tests.conftest import API_PREFIX, auth_headers

API_AI_SETTINGS = f"{API_PREFIX}/settings/ai"


@pytest.fixture(autouse=True)
def _stub_probe_response_format(monkeypatch: pytest.MonkeyPatch) -> None:
    """По умолчанию проверка response_format не ходит в сеть (можно переопределить)."""

    async def fake_probe(base_url: str, api_key: str, model: str) -> bool | None:
        return None

    monkeypatch.setattr("app.services.ai_client.probe_response_format", fake_probe)


NEW_USER = {
    "login": "petrov_ai",
    "email": "petrov_ai@example.com",
    "last_name": "Петров",
    "first_name": "Пётр",
    "patronymic": "Петрович",
    "password": "secure-pass-123",
}


async def _login_as_user_without_manage(client: AsyncClient, admin_token: str) -> str:
    """Пользователь с базовой ролью: право plans:manage отсутствует."""
    roles = await client.get(f"{API_PREFIX}/roles", headers=auth_headers(admin_token))
    assert roles.status_code == 200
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


@pytest.mark.asyncio
async def test_get_default_settings(client: AsyncClient, admin_token: str) -> None:
    response = await client.get(API_AI_SETTINGS, headers=auth_headers(admin_token))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["base_url"] == ""
    assert body["model"] == ""
    assert body["has_api_key"] is False
    assert body["api_key_hint"] is None
    assert body["supports_response_format"] is None


@pytest.mark.asyncio
async def test_update_settings_keeps_key_untouched(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fake_probe(base_url: str, api_key: str, model: str) -> bool | None:
        return True

    monkeypatch.setattr("app.services.ai_client.probe_response_format", fake_probe)
    first = await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://ai.local/v1", "api_key": "sk-abc123", "model": "gpt-test"},
        headers=auth_headers(admin_token),
    )
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["base_url"] == "http://ai.local/v1"
    assert body["model"] == "gpt-test"
    assert body["has_api_key"] is True
    assert body["api_key_hint"].endswith("c123")
    assert "sk-abc123" not in first.text
    # Провайдер проверен при первом сохранении — response_format поддерживается.
    assert body["supports_response_format"] is True

    # Второе сохранение без ключа не затирает прежний ключ.
    second = await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://other.local/v1"},
        headers=auth_headers(admin_token),
    )
    assert second.status_code == 200, second.text
    updated = second.json()
    assert updated["base_url"] == "http://other.local/v1"
    assert updated["has_api_key"] is True
    assert updated["api_key_hint"].endswith("c123")
    # Ссылка сменилась — модель проверяется заново, флаг сохраняется.
    assert updated["supports_response_format"] is True


@pytest.mark.asyncio
async def test_probe_runs_only_on_provider_change(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Проверка response_format выполняется при смене модели/ссылки, а не на каждом запросе."""
    probes: list[tuple[str, str]] = []

    async def fake_probe(base_url: str, api_key: str, model: str) -> bool | None:
        probes.append((base_url, model))
        return True

    monkeypatch.setattr("app.services.ai_client.probe_response_format", fake_probe)
    created = await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://ai.local/v1", "api_key": "sk-abc123", "model": "gpt-test"},
        headers=auth_headers(admin_token),
    )
    assert created.status_code == 200
    assert probes == [("http://ai.local/v1", "gpt-test")]

    probes.clear()
    # Сохранение без изменения провайдера — без новой проверки.
    untouched = await client.put(
        API_AI_SETTINGS,
        json={"api_key": "sk-newkey456"},
        headers=auth_headers(admin_token),
    )
    assert untouched.status_code == 200
    assert probes == []
    assert untouched.json()["supports_response_format"] is True

    # Смена модели — проверка выполняется снова.
    changed = await client.put(
        API_AI_SETTINGS,
        json={"model": "gpt-next"},
        headers=auth_headers(admin_token),
    )
    assert changed.status_code == 200
    assert probes == [("http://ai.local/v1", "gpt-next")]
    assert changed.json()["supports_response_format"] is True


@pytest.mark.asyncio
async def test_probe_unsupported_model_saves_false(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Модель отклоняет response_format — флаг False, запросы пойдут как обычно."""

    async def fake_probe(base_url: str, api_key: str, model: str) -> bool | None:
        return False

    monkeypatch.setattr("app.services.ai_client.probe_response_format", fake_probe)
    response = await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://ai.local/v1", "api_key": "sk-abc123", "model": "old-model"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["supports_response_format"] is False


@pytest.mark.asyncio
async def test_probe_unavailable_saves_none(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Провайдер недоступен для проверки — флаг остаётся непроверенным (None)."""

    async def fake_probe(base_url: str, api_key: str, model: str) -> bool | None:
        return None

    monkeypatch.setattr("app.services.ai_client.probe_response_format", fake_probe)
    response = await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://ai.local/v1", "api_key": "sk-abc123", "model": "gpt-test"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["supports_response_format"] is None


@pytest.mark.asyncio
async def test_settings_denied_without_permission(client: AsyncClient, admin_token: str) -> None:
    user_token = await _login_as_user_without_manage(client, admin_token)
    denied = await client.put(
        API_AI_SETTINGS,
        json={"model": "gpt-test"},
        headers=auth_headers(user_token),
    )
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Требуется право: ai:manage"


@pytest.mark.asyncio
async def test_settings_denied_for_manager(client: AsyncClient, admin_token: str) -> None:
    """Настройки ИИ доступны только администратору: у менеджера права ai:manage нет."""
    headers = auth_headers(admin_token)
    roles = await client.get(f"{API_PREFIX}/roles", headers=headers)
    assert roles.status_code == 200
    manager_role = next(role for role in roles.json() if role["code"] == "manager")
    created = await client.post(
        f"{API_PREFIX}/users",
        json={
            "login": "manager_ai",
            "email": "manager_ai@example.com",
            "last_name": "Менеджеров",
            "first_name": "Менеджер",
            "patronymic": "Менеджерович",
            "password": "secure-pass-123",
            "role_id": manager_role["id"],
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    login = await client.post(
        f"{API_PREFIX}/auth/jwt/login",
        data={"username": "manager_ai", "password": "secure-pass-123"},
    )
    assert login.status_code == 200, login.text
    manager_token: str = login.json()["access_token"]

    denied = await client.get(API_AI_SETTINGS, headers=auth_headers(manager_token))
    assert denied.status_code == 403
    assert denied.json()["detail"] == "Требуется право: ai:manage"


@pytest.mark.asyncio
async def test_ai_test_sends_short_request(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://saved.local/v1", "api_key": "sk-saved", "model": "saved-model"},
        headers=auth_headers(admin_token),
    )
    captured: dict[str, str] = {}

    async def fake_complete(
        base_url: str, api_key: str, model: str, system_prompt: str, user_text: str
    ) -> str:
        captured.update(base_url=base_url, api_key=api_key, model=model)
        return "Работает."

    monkeypatch.setattr("app.api.v1.endpoints.ai_settings.ai_client.complete", fake_complete)
    # Значения из формы перекрывают сохранённые настройки.
    response = await client.post(
        f"{API_AI_SETTINGS}/test",
        json={"base_url": "http://form.local/v1", "api_key": "sk-form", "model": "form-model"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body == {"ok": True, "model": "form-model", "reply": "Работает."}
    assert captured == {
        "base_url": "http://form.local/v1",
        "api_key": "sk-form",
        "model": "form-model",
    }

    # Без тела запроса используются сохранённые настройки.
    response = await client.post(f"{API_AI_SETTINGS}/test", headers=auth_headers(admin_token))
    assert response.status_code == 200, response.text
    assert response.json()["model"] == "saved-model"


@pytest.mark.asyncio
async def test_ai_test_requires_model(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail_complete(
        base_url: str, api_key: str, model: str, system_prompt: str, user_text: str
    ) -> str:
        raise AssertionError("запрос не должен выполняться без модели")

    monkeypatch.setattr("app.api.v1.endpoints.ai_settings.ai_client.complete", fail_complete)
    response = await client.post(f"{API_AI_SETTINGS}/test", headers=auth_headers(admin_token))
    assert response.status_code == 422
    assert "Укажите ссылку" in response.json()["detail"]


@pytest.mark.asyncio
async def test_ai_test_reports_provider_error(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://saved.local/v1", "model": "saved-model"},
        headers=auth_headers(admin_token),
    )

    async def failing_complete(
        base_url: str, api_key: str, model: str, system_prompt: str, user_text: str
    ) -> str:
        raise AiRequestError("Провайдер ИИ вернул ошибку 401")

    monkeypatch.setattr("app.api.v1.endpoints.ai_settings.ai_client.complete", failing_complete)
    response = await client.post(f"{API_AI_SETTINGS}/test", headers=auth_headers(admin_token))
    assert response.status_code == 422
    detail: str = response.json()["detail"]
    assert "Проверка не прошла" in detail
    assert "401" in detail


@pytest.mark.asyncio
async def test_models_list_from_provider(
    client: AsyncClient, admin_token: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    await client.put(
        API_AI_SETTINGS,
        json={"base_url": "http://saved.local/v1", "api_key": "sk-saved"},
        headers=auth_headers(admin_token),
    )
    captured: dict[str, str] = {}

    async def fake_fetch_models(base_url: str, api_key: str) -> list[str]:
        captured.update(base_url=base_url, api_key=api_key)
        return ["model-a", "model-b"]

    monkeypatch.setattr(
        "app.api.v1.endpoints.ai_settings.ai_client.fetch_models", fake_fetch_models
    )
    # Значения из формы перекрывают сохранённые настройки.
    response = await client.post(
        f"{API_AI_SETTINGS}/models",
        json={"base_url": "http://form.local/v1", "api_key": "sk-form"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()] == ["model-a", "model-b"]
    assert captured == {"base_url": "http://form.local/v1", "api_key": "sk-form"}

    # Без тела запроса используются сохранённые ссылка и ключ.
    response = await client.post(f"{API_AI_SETTINGS}/models", headers=auth_headers(admin_token))
    assert response.status_code == 200, response.text
    assert captured == {"base_url": "http://saved.local/v1", "api_key": "sk-saved"}
