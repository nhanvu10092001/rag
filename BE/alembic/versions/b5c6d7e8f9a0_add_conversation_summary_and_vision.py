"""add conversation_summary and support vision in chat

Revision ID: b5c6d7e8f9a0
Revises: a3b4c5d6e7f8
Create Date: 2026-05-09 22:40:00.000000
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "b5c6d7e8f9a0"
down_revision = "a3b4c5d6e7f8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # AI-3: conversation memory summarization
    op.add_column(
        "chat_threads",
        sa.Column("conversation_summary", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("chat_threads", "conversation_summary")
