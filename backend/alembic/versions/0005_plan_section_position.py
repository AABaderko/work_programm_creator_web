"""Сохранить порядок разделов учебного плана из файла.

Revision ID: 0005_plan_section_position
Revises: 0004_educational_plans
Create Date: 2026-11-25
"""

from collections import defaultdict
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_plan_section_position"
down_revision: str | None = "0004_educational_plans"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("plan_sections", sa.Column("position", sa.Integer(), nullable=True))
    connection = op.get_bind()
    rows = connection.execute(
        sa.text("SELECT id, plan_id, number FROM plan_sections ORDER BY plan_id, number")
    ).fetchall()
    counters: defaultdict[str, int] = defaultdict(int)
    for row in rows:
        counters[str(row.plan_id)] += 1
        connection.execute(
            sa.text("UPDATE plan_sections SET position = :position WHERE id = :id"),
            {"position": counters[str(row.plan_id)], "id": row.id},
        )
    op.alter_column("plan_sections", "position", existing_type=sa.Integer(), nullable=False)


def downgrade() -> None:
    op.drop_column("plan_sections", "position")
