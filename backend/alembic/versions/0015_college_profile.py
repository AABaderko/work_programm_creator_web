"""Профиль образовательной организации (раздел «Колледж»).

Revision ID: 0015_college_profile
Revises: 0014_clean_competency_names
Create Date: 2026-12-02
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015_college_profile"
down_revision: str | None = "0014_clean_competency_names"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "college_profile",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "ministry_name",
            sa.String(length=255),
            nullable=False,
            server_default="Министерство образования Кузбасса",
        ),
        sa.Column(
            "organization_name",
            sa.String(length=500),
            nullable=False,
            server_default="",
        ),
        sa.Column(
            "organization_short_name",
            sa.String(length=255),
            nullable=False,
            server_default="",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.execute(
        sa.text(
            "INSERT INTO college_profile "
            "(id, ministry_name, organization_name, organization_short_name) "
            "VALUES (:id, :ministry, '', '')"
        ).bindparams(
            id=uuid.uuid4(),
            ministry="Министерство образования Кузбасса",
        )
    )


def downgrade() -> None:
    op.drop_table("college_profile")
