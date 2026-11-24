"""Репозитории — только запросы к базе данных."""

from app.repositories.cmk import CmkRepository
from app.repositories.department import DepartmentRepository
from app.repositories.position import PositionRepository
from app.repositories.role import RoleRepository
from app.repositories.user import UserRepository

__all__ = [
    "CmkRepository",
    "DepartmentRepository",
    "PositionRepository",
    "RoleRepository",
    "UserRepository",
]
