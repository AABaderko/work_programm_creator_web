"""Настройки ИИ и извлечённые ИИ программы в файлах примерных программ."""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0028_sample_ai"
down_revision: str | None = "0027_work_program_editions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("base_url", sa.String(500), nullable=False, server_default=""),
        sa.Column("api_key", sa.String(500), nullable=False, server_default=""),
        sa.Column("model", sa.String(200), nullable=False, server_default=""),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.add_column(
        "sample_programs",
        sa.Column("status", sa.String(20), nullable=False, server_default="ready"),
    )
    op.add_column("sample_programs", sa.Column("ai_error", sa.Text(), nullable=True))
    op.add_column("sample_programs", sa.Column("spec_code", sa.String(50), nullable=True))
    op.create_table(
        "sample_program_contents",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "sample_program_id",
            sa.Uuid(),
            sa.ForeignKey("sample_programs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("discipline_code", sa.String(50), nullable=True),
        sa.Column("discipline_name", sa.String(500), nullable=False),
        sa.Column("spec_code", sa.String(50), nullable=True),
        sa.Column("data", JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_sample_program_contents_sample_program_id",
        "sample_program_contents",
        ["sample_program_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_sample_program_contents_sample_program_id",
        table_name="sample_program_contents",
    )
    op.drop_table("sample_program_contents")
    op.drop_column("sample_programs", "spec_code")
    op.drop_column("sample_programs", "ai_error")
    op.drop_column("sample_programs", "status")
    op.drop_table("ai_settings")
