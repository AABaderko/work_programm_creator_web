"""Архивирование предыдущих версий учебного плана.

Revision ID: 0007_plan_archiving
Revises: 0006_file_order_competency_int
Create Date: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007_plan_archiving"
down_revision: str | None = "0006_file_order_competency_int"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "educational_plans",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index(
        "ix_educational_plans_is_active", "educational_plans", ["is_active"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_educational_plans_is_active", table_name="educational_plans")
    op.drop_column("educational_plans", "is_active")
