from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi_users import exceptions as users_exceptions
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings


class AppError(Exception):
    """Базовая бизнес-ошибка. Отдаётся в формате {"detail": "..."}."""

    status_code: int = status.HTTP_400_BAD_REQUEST
    detail: str = "Ошибка запроса"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.detail
        super().__init__(self.detail)


class NotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    detail = "Объект не найден"


class ConflictError(AppError):
    status_code = status.HTTP_409_CONFLICT
    detail = "Конфликт данных"


class PlanUpdateConfirmationRequired(ConflictError):
    detail = "Требуется подтверждение обновления учебного плана"


class ForbiddenError(AppError):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "Недостаточно прав"


class ValidationError(AppError):
    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    detail = "Некорректные данные"


def _error_response(status_code: int, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detail})


def register_exception_handlers(app: FastAPI) -> None:
    """Единый формат ошибок для доменных и библиотечных исключений."""

    @app.exception_handler(AppError)
    async def _app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc.status_code, exc.detail)

    @app.exception_handler(users_exceptions.UserAlreadyExists)
    async def _user_exists_handler(_: Request, __: Exception) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT,
            "Пользователь с таким email или логином уже существует",
        )

    @app.exception_handler(users_exceptions.UserNotExists)
    async def _user_not_exists_handler(_: Request, __: Exception) -> JSONResponse:
        return _error_response(status.HTTP_404_NOT_FOUND, "Пользователь не найден")

    @app.exception_handler(users_exceptions.UserInactive)
    async def _user_inactive_handler(_: Request, __: Exception) -> JSONResponse:
        return _error_response(status.HTTP_403_FORBIDDEN, "Учётная запись отключена")

    @app.exception_handler(users_exceptions.InvalidPasswordException)
    async def _invalid_password_handler(
        _: Request, exc: users_exceptions.InvalidPasswordException
    ) -> JSONResponse:
        return _error_response(status.HTTP_400_BAD_REQUEST, exc.reason or "Некорректный пароль")

    @app.exception_handler(users_exceptions.InvalidID)
    async def _invalid_id_handler(_: Request, __: Exception) -> JSONResponse:
        return _error_response(status.HTTP_400_BAD_REQUEST, "Некорректный идентификатор")

    @app.exception_handler(IntegrityError)
    async def _integrity_error_handler(_: Request, __: IntegrityError) -> JSONResponse:
        return _error_response(
            status.HTTP_409_CONFLICT,
            "Нарушено ограничение целостности данных",
        )

    @app.exception_handler(Exception)
    async def _unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
        settings = get_settings()
        detail = f"Внутренняя ошибка сервера: {exc}" if settings.debug else "Внутренняя ошибка"
        return _error_response(status.HTTP_500_INTERNAL_SERVER_ERROR, detail)
