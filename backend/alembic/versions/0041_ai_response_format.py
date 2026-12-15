"""Возможность провайдера ИИ принимать response_format.

Revision ID: 0041
Revises: 0040
Create Date: 2026-12-15

В `ai_settings` добавляется флаг `supports_response_format`: умеет ли
выбранная модель/агрегатор принимать `response_format json_object`.
Проверяется один раз — при смене настроек провайдера — и используется в
запросах к ИИ, только если проверка прошла успешно. NULL — проверка
не проводилась (в этом случае запросы идут без `response_format`).
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0041_ai_response_format"
down_revision: str | None = "0040_user_name_split"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "ai_settings",
        sa.Column("supports_response_format", sa.Boolean(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("ai_settings", "supports_response_format")
