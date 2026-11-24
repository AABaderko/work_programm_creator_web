"""user structure: full name, positions, departments, cmks

Revision ID: 0002_user_structure
Revises: 0001_initial
Create Date: 2026-11-23

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_user_structure"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "positions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("is_system", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_positions_code"), "positions", ["code"], unique=True)

    op.create_table(
        "departments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("is_system", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("head_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["head_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_departments_code"), "departments", ["code"], unique=True)
    op.create_index(op.f("ix_departments_head_id"), "departments", ["head_id"], unique=False)

    op.create_table(
        "cmks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("is_system", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("chair_id", sa.Uuid(), nullable=True),
        sa.Column("department_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["chair_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["department_id"], ["departments.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_cmks_code"), "cmks", ["code"], unique=True)
    op.create_index(op.f("ix_cmks_chair_id"), "cmks", ["chair_id"], unique=False)
    op.create_index(op.f("ix_cmks_department_id"), "cmks", ["department_id"], unique=False)

    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("full_name", sa.String(length=200), nullable=True))
    op.execute("UPDATE users SET full_name = login WHERE full_name IS NULL")
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("full_name", existing_type=sa.String(length=200), nullable=False)
        batch_op.add_column(sa.Column("position_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("cmk_id", sa.Uuid(), nullable=True))
        batch_op.create_foreign_key(
            "fk_users_position_id", "positions", ["position_id"], ["id"], ondelete="RESTRICT"
        )
        batch_op.create_foreign_key(
            "fk_users_cmk_id", "cmks", ["cmk_id"], ["id"], ondelete="RESTRICT"
        )
    op.create_index(op.f("ix_users_position_id"), "users", ["position_id"], unique=False)
    op.create_index(op.f("ix_users_cmk_id"), "users", ["cmk_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_users_cmk_id"), table_name="users")
    op.drop_index(op.f("ix_users_position_id"), table_name="users")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint("fk_users_cmk_id", type_="foreignkey")
        batch_op.drop_constraint("fk_users_position_id", type_="foreignkey")
        batch_op.drop_column("cmk_id")
        batch_op.drop_column("position_id")
        batch_op.drop_column("full_name")

    op.drop_index(op.f("ix_cmks_department_id"), table_name="cmks")
    op.drop_index(op.f("ix_cmks_chair_id"), table_name="cmks")
    op.drop_index(op.f("ix_cmks_code"), table_name="cmks")
    op.drop_table("cmks")
    op.drop_index(op.f("ix_departments_head_id"), table_name="departments")
    op.drop_index(op.f("ix_departments_code"), table_name="departments")
    op.drop_table("departments")
    op.drop_index(op.f("ix_positions_code"), table_name="positions")
    op.drop_table("positions")
