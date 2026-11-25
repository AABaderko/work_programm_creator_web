"""Справочник кодов специальностей с отделениями.

Revision ID: 0008_specialty_departments
Revises: 0007_plan_archiving
Create Date: 2026-11-25
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008_specialty_departments"
down_revision: str | None = "0007_plan_archiving"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "specialty_departments",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("spec_code", sa.String(length=50), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=True),
        sa.ForeignKeyConstraint(["department_id"], ["departments.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("spec_code", name="uq_specialty_department_spec_code"),
    )
    op.create_index(
        "ix_specialty_departments_department_id",
        "specialty_departments",
        ["department_id"],
        unique=False,
    )

    connection = op.get_bind()
    codes = (
        connection.execute(sa.text("SELECT DISTINCT spec_code FROM educational_plans"))
        .scalars()
        .all()
    )
    for code in codes:
        connection.execute(
            sa.text(
                "INSERT INTO specialty_departments (id, spec_code, department_id) "
                "VALUES (:id, :spec_code, NULL)"
            ),
            {"id": str(uuid.uuid4()), "spec_code": code},
        )


def downgrade() -> None:
    op.drop_index("ix_specialty_departments_department_id", table_name="specialty_departments")
    op.drop_table("specialty_departments")
