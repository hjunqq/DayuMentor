"""add_sub_group_mutex

Revision ID: d59a3003ae22
Revises: c48f20029d11
Create Date: 2026-12-23 04:22:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d59a3003ae22"
down_revision: Union[str, None] = "c48f20029d11"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "directions",
        sa.Column("enforce_group_mutex", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "mentors",
        sa.Column("sub_group", sa.String(length=32), nullable=False, server_default=""),
    )


def downgrade() -> None:
    op.drop_column("mentors", "sub_group")
    op.drop_column("directions", "enforce_group_mutex")
