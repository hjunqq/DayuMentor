"""add_mentor_portal_and_contacts

Revision ID: f72c5005cg44
Revises: e61b4004bf33
Create Date: 2026-12-24 16:40:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f72c5005cg44"
down_revision: Union[str, None] = "e61b4004bf33"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("students", sa.Column("phone", sa.String(length=64), nullable=False, server_default=""))
    op.add_column("students", sa.Column("email", sa.String(length=160), nullable=False, server_default=""))

    op.add_column("mentors", sa.Column("email", sa.String(length=160), nullable=False, server_default=""))
    op.add_column("mentors", sa.Column("phone", sa.String(length=64), nullable=False, server_default=""))
    op.add_column("mentors", sa.Column("office", sa.String(length=160), nullable=False, server_default=""))
    op.add_column("mentors", sa.Column("access_code_hash", sa.String(length=255), nullable=False, server_default=""))
    op.add_column("mentors", sa.Column("access_code_cipher", sa.Text(), nullable=False, server_default=""))
    op.add_column("mentors", sa.Column("failed_login_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("mentors", sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))
    op.add_column("mentors", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("mentors", "last_login_at")
    op.drop_column("mentors", "locked_until")
    op.drop_column("mentors", "failed_login_count")
    op.drop_column("mentors", "access_code_cipher")
    op.drop_column("mentors", "access_code_hash")
    op.drop_column("mentors", "office")
    op.drop_column("mentors", "phone")
    op.drop_column("mentors", "email")

    op.drop_column("students", "email")
    op.drop_column("students", "phone")
