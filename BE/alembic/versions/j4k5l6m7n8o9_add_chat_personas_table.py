"""INT-2: Add chat_personas table

Revision ID: j4k5l6m7n8o9
Revises: i3j4k5l6m7n8
Create Date: 2026-05-12 21:07:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = "j4k5l6m7n8o9"
down_revision: Union[str, None] = "i3j4k5l6m7n8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "chat_personas",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("avatar_emoji", sa.String(10), nullable=False, server_default="🤖"),
        sa.Column("system_prompt", sa.Text(), nullable=False),
        sa.Column("welcome_message", sa.Text(), nullable=True),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("is_public", sa.Boolean(), server_default=sa.text("true")),
        sa.Column("is_builtin", sa.Boolean(), server_default=sa.text("false")),
        sa.Column("author_id", sa.String(64), nullable=True),
        sa.Column("usage_count", sa.Integer(), server_default=sa.text("0")),
        sa.Column("color", sa.String(7), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chat_personas_name", "chat_personas", ["name"])
    op.create_index("ix_chat_personas_category", "chat_personas", ["category"])
    op.create_index("ix_chat_personas_author_id", "chat_personas", ["author_id"])


def downgrade() -> None:
    op.drop_index("ix_chat_personas_author_id", table_name="chat_personas")
    op.drop_index("ix_chat_personas_category", table_name="chat_personas")
    op.drop_index("ix_chat_personas_name", table_name="chat_personas")
    op.drop_table("chat_personas")
