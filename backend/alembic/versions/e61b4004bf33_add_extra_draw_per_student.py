"""add_extra_draw_per_student

Revision ID: e61b4004bf33
Revises: d59a3003ae22
Create Date: 2026-12-23 10:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e61b4004bf33"
down_revision: Union[str, None] = "d59a3003ae22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "majors",
        sa.Column("extra_draw_per_student", sa.Integer(), nullable=False, server_default="1"),
    )


def downgrade() -> None:
    op.drop_column("majors", "extra_draw_per_student")
