"""Порядок дисциплин/практик из файла и числовой номер компетенции.

Revision ID: 0006_file_order_and_numeric_competencies
Revises: 0005_plan_section_position
Create Date: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_file_order_competency_int"
down_revision: str | None = "0005_plan_section_position"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _add_position(table: str) -> None:
    op.add_column(table, sa.Column("position", sa.Integer(), nullable=True))
    op.execute(
        f"""
        UPDATE {table} AS target
        SET position = ordered.position
        FROM (
            SELECT id, row_number() OVER (PARTITION BY plan_id ORDER BY id) - 1 AS position
            FROM {table}
        ) AS ordered
        WHERE target.id = ordered.id
        """
    )
    op.alter_column(table, "position", existing_type=sa.Integer(), nullable=False)


def upgrade() -> None:
    _add_position("disciplines")
    _add_position("practices")
    op.alter_column(
        "competencies",
        "code",
        existing_type=sa.String(length=50),
        type_=sa.Integer(),
        postgresql_using="code::integer",
    )


def downgrade() -> None:
    op.alter_column(
        "competencies",
        "code",
        existing_type=sa.Integer(),
        type_=sa.String(length=50),
        postgresql_using="code::text",
    )
    op.drop_column("practices", "position")
    op.drop_column("disciplines", "position")
