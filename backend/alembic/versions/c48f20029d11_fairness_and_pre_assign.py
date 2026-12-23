"""fairness_and_pre_assign

Revision ID: c48f20029d11
Revises: b27a10018b63
Create Date: 2026-12-23 03:30:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c48f20029d11"
down_revision: Union[str, None] = "b27a10018b63"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    op.add_column(
        "activities",
        sa.Column("pool_commitment_hash", sa.String(length=64), nullable=False, server_default=""),
    )
    op.add_column(
        "directions",
        sa.Column("pre_assigned_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "directions",
        sa.Column("pool_commitment_hash", sa.String(length=64), nullable=False, server_default=""),
    )
    op.add_column(
        "draw_records",
        sa.Column("remark", sa.String(length=255), nullable=False, server_default=""),
    )

    op.create_table(
        "pre_assignments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("activity_id", sa.Integer(), nullable=False),
        sa.Column("direction_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("mentor_id", sa.Integer(), nullable=False),
        sa.Column("remark", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("created_by_id", sa.Integer(), nullable=True),
        sa.Column("created_by_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["activity_id"], ["activities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["direction_id"], ["directions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["mentor_id"], ["mentors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["admins.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("activity_id", "student_id", "mentor_id", name="uq_pre_assign_student_mentor"),
    )
    op.create_index("ix_pre_assign_act_dir", "pre_assignments", ["activity_id", "direction_id"], unique=False)
    op.create_index(op.f("ix_pre_assignments_activity_id"), "pre_assignments", ["activity_id"], unique=False)
    op.create_index(op.f("ix_pre_assignments_direction_id"), "pre_assignments", ["direction_id"], unique=False)
    op.create_index(op.f("ix_pre_assignments_student_id"), "pre_assignments", ["student_id"], unique=False)
    op.create_index(op.f("ix_pre_assignments_mentor_id"), "pre_assignments", ["mentor_id"], unique=False)

    if dialect == "postgresql":
        op.execute("ALTER TABLE pool_tickets DROP CONSTRAINT IF EXISTS ticket_type")
        op.alter_column(
            "pool_tickets",
            "ticket_type",
            existing_type=sa.VARCHAR(length=5),
            type_=sa.String(length=32),
            existing_nullable=False,
        )
        op.create_check_constraint(
            "ticket_type",
            "pool_tickets",
            "ticket_type IN ('BASE', 'EXTRA', 'PRE_ASSIGNED')",
        )

        op.execute("ALTER TABLE draw_records DROP CONSTRAINT IF EXISTS draw_source")
        op.alter_column(
            "draw_records",
            "source",
            existing_type=sa.VARCHAR(length=14),
            type_=sa.String(length=32),
            existing_nullable=False,
        )
        op.create_check_constraint(
            "draw_source",
            "draw_records",
            "source IN ('STUDENT_ONLINE', 'ADMIN_MAKEUP', 'PRE_ASSIGNED')",
        )


def downgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    if dialect == "postgresql":
        op.execute("ALTER TABLE draw_records DROP CONSTRAINT IF EXISTS draw_source")
        op.alter_column(
            "draw_records",
            "source",
            existing_type=sa.String(length=32),
            type_=sa.VARCHAR(length=14),
            existing_nullable=False,
        )
        op.create_check_constraint(
            "draw_source",
            "draw_records",
            "source IN ('STUDENT_ONLINE', 'ADMIN_MAKEUP')",
        )
        op.execute("ALTER TABLE pool_tickets DROP CONSTRAINT IF EXISTS ticket_type")
        op.alter_column(
            "pool_tickets",
            "ticket_type",
            existing_type=sa.String(length=32),
            type_=sa.VARCHAR(length=5),
            existing_nullable=False,
        )
        op.create_check_constraint(
            "ticket_type",
            "pool_tickets",
            "ticket_type IN ('BASE', 'EXTRA')",
        )

    op.drop_index(op.f("ix_pre_assignments_mentor_id"), table_name="pre_assignments")
    op.drop_index(op.f("ix_pre_assignments_student_id"), table_name="pre_assignments")
    op.drop_index(op.f("ix_pre_assignments_direction_id"), table_name="pre_assignments")
    op.drop_index(op.f("ix_pre_assignments_activity_id"), table_name="pre_assignments")
    op.drop_index("ix_pre_assign_act_dir", table_name="pre_assignments")
    op.drop_table("pre_assignments")

    op.drop_column("draw_records", "remark")
    op.drop_column("directions", "pool_commitment_hash")
    op.drop_column("directions", "pre_assigned_count")
    op.drop_column("activities", "pool_commitment_hash")
