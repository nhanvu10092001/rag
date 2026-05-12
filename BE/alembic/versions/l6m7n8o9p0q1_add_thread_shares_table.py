"""RT-6: Add thread_shares table

Revision ID: l6m7n8o9p0q1
Revises: k5l6m7n8o9p0
Create Date: 2026-05-12 21:09:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "l6m7n8o9p0q1"
down_revision: Union[str, None] = "k5l6m7n8o9p0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "thread_shares",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("thread_id", sa.String(64), nullable=False),
        sa.Column("share_token", sa.String(64), unique=True, nullable=False),
        sa.Column("created_by", sa.String(64), nullable=False),
        sa.Column("access_level", sa.String(20), nullable=False, server_default="public"),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("view_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_thread_shares_thread_id", "thread_shares", ["thread_id"])
    op.create_index("ix_thread_shares_share_token", "thread_shares", ["share_token"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_thread_shares_share_token", table_name="thread_shares")
    op.drop_index("ix_thread_shares_thread_id", table_name="thread_shares")
    op.drop_table("thread_shares")
