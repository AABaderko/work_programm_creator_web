"""remove cmk department

Revision ID: 0003_remove_cmk_department
Revises: 0002_user_structure
Create Date: 2026-11-24

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_remove_cmk_department"
down_revision: str | None = "0002_user_structure"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index(op.f("ix_cmks_department_id"), table_name="cmks")
    op.drop_constraint("cmks_department_id_fkey", "cmks", type_="foreignkey")
    op.drop_column("cmks", "department_id")
    op.execute("UPDATE cmks SET is_system = false WHERE is_system = true")
    op.execute("UPDATE departments SET is_system = false WHERE is_system = true")


def downgrade() -> None:
    op.add_column("cmks", sa.Column("department_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "cmks_department_id_fkey",
        "cmks",
        "departments",
        ["department_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(op.f("ix_cmks_department_id"), "cmks", ["department_id"], unique=False)
