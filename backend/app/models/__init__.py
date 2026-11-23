"""SQLAlchemy-модели. Импортируются для регистрации в metadata."""

from app.models.role import Role
from app.models.user import User

__all__ = ["Role", "User"]
