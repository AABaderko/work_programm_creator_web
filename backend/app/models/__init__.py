"""SQLAlchemy-модели. Импортируются для регистрации в metadata."""

from app.models.cmk import Cmk
from app.models.department import Department
from app.models.position import Position
from app.models.role import Role
from app.models.user import User

__all__ = ["Cmk", "Department", "Position", "Role", "User"]
