"""add educational plans

Revision ID: 0004_educational_plans
Revises: 0003_remove_cmk_department
Create Date: 2026-11-24

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_educational_plans"
down_revision: str | None = "0003_remove_cmk_department"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


DISCIPLINE_HOUR_COLUMNS = (
    "total_hours",
    "self_study_hours",
    "consultation_hours",
    "mandatory_hours",
    "theory_hours",
    "practice_hours",
    "lab_hours",
    "seminar_hours",
    "individual_hours",
    "group_hours",
    "course_project_hours",
    "attestation_hours",
    "project_hours",
)

SEMESTER_HOUR_COLUMNS = (
    "self_study_hours",
    "consultation_hours",
    "total_hours",
    "lecture_hours",
    "practice_hours",
    "lab_hours",
    "seminar_hours",
    "individual_hours",
    "group_hours",
    "course_project_hours",
    "attestation_hours",
    "project_hours",
)


def upgrade() -> None:
    op.create_table(
        "educational_plans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("group_name", sa.String(length=100), nullable=True),
        sa.Column("spec_code", sa.String(length=50), nullable=False),
        sa.Column("spec_name", sa.String(length=500), nullable=False),
        sa.Column("fgos_version", sa.String(length=10), nullable=False),
        sa.Column("document_type", sa.String(length=10), nullable=False),
        sa.Column("ed_form", sa.String(length=20), nullable=False),
        sa.Column("year_begin", sa.Integer(), nullable=False),
        sa.Column("fgos_number", sa.String(length=50), nullable=True),
        sa.Column("fgos_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ratif_number", sa.String(length=50), nullable=True),
        sa.Column("ratif_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_educational_plans_spec_code"), "educational_plans", ["spec_code"], unique=False
    )

    op.create_table(
        "base_sections",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("parent_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["parent_id"], ["base_sections.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "plan_sections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=300), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("group_code", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["plan_id"], ["educational_plans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_plan_sections_plan_id"), "plan_sections", ["plan_id"], unique=False)

    op.create_table(
        "competencies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("index", sa.String(length=50), nullable=False),
        sa.Column("name", sa.String(length=1000), nullable=False),
        sa.Column("code", sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(["plan_id"], ["educational_plans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plan_id", "code", name="uq_competency_plan_code"),
    )
    op.create_index(op.f("ix_competencies_plan_id"), "competencies", ["plan_id"], unique=False)

    op.create_table(
        "disciplines",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("section_id", sa.Uuid(), nullable=True),
        sa.Column("index", sa.String(length=50), nullable=True),
        sa.Column("name", sa.String(length=500), nullable=False),
        *[sa.Column(column, sa.Integer(), nullable=True) for column in DISCIPLINE_HOUR_COLUMNS],
        sa.ForeignKeyConstraint(["plan_id"], ["educational_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["section_id"], ["plan_sections.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_disciplines_plan_id"), "disciplines", ["plan_id"], unique=False)
    op.create_index(op.f("ix_disciplines_section_id"), "disciplines", ["section_id"], unique=False)

    op.create_table(
        "discipline_semesters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("discipline_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        *[sa.Column(column, sa.Integer(), nullable=True) for column in SEMESTER_HOUR_COLUMNS],
        sa.ForeignKeyConstraint(["discipline_id"], ["disciplines.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_discipline_semesters_discipline_id"),
        "discipline_semesters",
        ["discipline_id"],
        unique=False,
    )

    op.create_table(
        "discipline_controls",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("discipline_id", sa.Uuid(), nullable=False),
        sa.Column("semester_id", sa.Uuid(), nullable=False),
        sa.Column("control_type", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["discipline_id"], ["disciplines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["semester_id"], ["discipline_semesters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_discipline_controls_discipline_id"),
        "discipline_controls",
        ["discipline_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_discipline_controls_semester_id"),
        "discipline_controls",
        ["semester_id"],
        unique=False,
    )

    op.create_table(
        "discipline_competencies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("discipline_id", sa.Uuid(), nullable=False),
        sa.Column("competency_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["discipline_id"], ["disciplines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["competency_id"], ["competencies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("discipline_id", "competency_id", name="uq_discipline_competency"),
    )
    op.create_index(
        op.f("ix_discipline_competencies_discipline_id"),
        "discipline_competencies",
        ["discipline_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_discipline_competencies_competency_id"),
        "discipline_competencies",
        ["competency_id"],
        unique=False,
    )

    op.create_table(
        "practices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("plan_id", sa.Uuid(), nullable=False),
        sa.Column("section_id", sa.Uuid(), nullable=True),
        sa.Column("index", sa.String(length=50), nullable=True),
        sa.Column("name", sa.String(length=500), nullable=False),
        sa.Column("total_hours", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["plan_id"], ["educational_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["section_id"], ["plan_sections.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_practices_plan_id"), "practices", ["plan_id"], unique=False)
    op.create_index(op.f("ix_practices_section_id"), "practices", ["section_id"], unique=False)

    op.create_table(
        "practice_semesters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("practice_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("hours", sa.Integer(), nullable=True),
        sa.Column("weeks", sa.Integer(), nullable=True),
        sa.Column("cwe", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(["practice_id"], ["practices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_practice_semesters_practice_id"),
        "practice_semesters",
        ["practice_id"],
        unique=False,
    )

    op.create_table(
        "practice_competencies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("practice_id", sa.Uuid(), nullable=False),
        sa.Column("competency_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["practice_id"], ["practices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["competency_id"], ["competencies.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("practice_id", "competency_id", name="uq_practice_competency"),
    )
    op.create_index(
        op.f("ix_practice_competencies_practice_id"),
        "practice_competencies",
        ["practice_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_practice_competencies_competency_id"),
        "practice_competencies",
        ["competency_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_practice_competencies_competency_id"), table_name="practice_competencies"
    )
    op.drop_index(op.f("ix_practice_competencies_practice_id"), table_name="practice_competencies")
    op.drop_table("practice_competencies")

    op.drop_index(op.f("ix_practice_semesters_practice_id"), table_name="practice_semesters")
    op.drop_table("practice_semesters")

    op.drop_index(op.f("ix_practices_section_id"), table_name="practices")
    op.drop_index(op.f("ix_practices_plan_id"), table_name="practices")
    op.drop_table("practices")

    op.drop_index(
        op.f("ix_discipline_competencies_competency_id"), table_name="discipline_competencies"
    )
    op.drop_index(
        op.f("ix_discipline_competencies_discipline_id"), table_name="discipline_competencies"
    )
    op.drop_table("discipline_competencies")

    op.drop_index(op.f("ix_discipline_controls_semester_id"), table_name="discipline_controls")
    op.drop_index(op.f("ix_discipline_controls_discipline_id"), table_name="discipline_controls")
    op.drop_table("discipline_controls")

    op.drop_index(op.f("ix_discipline_semesters_discipline_id"), table_name="discipline_semesters")
    op.drop_table("discipline_semesters")

    op.drop_index(op.f("ix_disciplines_section_id"), table_name="disciplines")
    op.drop_index(op.f("ix_disciplines_plan_id"), table_name="disciplines")
    op.drop_table("disciplines")

    op.drop_index(op.f("ix_competencies_plan_id"), table_name="competencies")
    op.drop_table("competencies")

    op.drop_index(op.f("ix_plan_sections_plan_id"), table_name="plan_sections")
    op.drop_table("plan_sections")

    op.drop_table("base_sections")

    op.drop_index(op.f("ix_educational_plans_spec_code"), table_name="educational_plans")
    op.drop_table("educational_plans")
