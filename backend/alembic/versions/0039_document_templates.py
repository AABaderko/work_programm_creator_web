"""Предопределённые шаблоны документов (рабочие программы, КТП)."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0039_document_templates"
down_revision: str | None = "0038_plan_ratif_name"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "document_templates",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("code", sa.String(100), nullable=False),
        sa.Column("group", sa.String(50), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "file_id",
            sa.Uuid(),
            sa.ForeignKey("stored_files.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_document_templates_code", "document_templates", ["code"], unique=True)
    op.create_index("ix_document_templates_group", "document_templates", ["group"])
    op.create_index("ix_document_templates_file_id", "document_templates", ["file_id"])


def downgrade() -> None:
    op.drop_index("ix_document_templates_file_id", table_name="document_templates")
    op.drop_index("ix_document_templates_group", table_name="document_templates")
    op.drop_index("ix_document_templates_code", table_name="document_templates")
    op.drop_table("document_templates")
