from fastapi_users_db_sqlalchemy.generics import GUID
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Базовый класс всех SQLAlchemy-моделей проекта."""


# Идентификатор пользователя задаёт fastapi-users типом GUID: на PostgreSQL это UUID,
# а на SQLite — CHAR(36) с дефисами. Все внешние ключи на users.id обязаны использовать
# этот же тип, иначе на SQLite значения не совпадают и связи (created_by, user) не
# загружаются, хотя колонка заполнена.
UserFkType = GUID
