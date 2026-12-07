"""Хранилище загруженных файлов и ссылка из учебного плана.

Revision ID: 0010_stored_files
Revises: 0009_remove_plan_archiving
Create Date: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_stored_files"
down_revision: str | None = "0009_remove_plan_archiving"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "stored_files",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("original_name", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=True),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("storage_key", sa.String(length=255), nullable=False),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("storage_key", name="uq_stored_file_storage_key"),
    )
    op.create_index("ix_stored_files_storage_key", "stored_files", ["storage_key"], unique=True)
    op.add_column("educational_plans", sa.Column("file_id", sa.Uuid(), nullable=True))
    op.create_index("ix_educational_plans_file_id", "educational_plans", ["file_id"], unique=False)
    op.create_foreign_key(
        "fk_educational_plans_file_id_stored_files",
        "educational_plans",
        "stored_files",
        ["file_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_educational_plans_file_id_stored_files", "educational_plans", type_="foreignkey"
    )
    op.drop_index("ix_educational_plans_file_id", table_name="educational_plans")
    op.drop_column("educational_plans", "file_id")
    op.drop_index("ix_stored_files_storage_key", table_name="stored_files")
    op.drop_table("stored_files")
