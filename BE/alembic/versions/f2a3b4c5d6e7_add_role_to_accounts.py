"""add role column to accounts table

Revision ID: f2a3b4c5d6e7
Revises: e5f6a7b8c9d0
Create Date: 2026-05-10

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "f2a3b4c5d6e7"
down_revision = "e5f6a7b8c9d0"
branch_labels = None
depends_on = None


def upgrade():
    # Add role column with default "user"
    op.add_column(
        "accounts",
        sa.Column("role", sa.String(20), nullable=False, server_default="user"),
    )
    # Sync existing superusers: set role = "superadmin" where is_superuser = true
    op.execute("UPDATE accounts SET role = 'superadmin' WHERE is_superuser = true")


def downgrade():
    op.drop_column("accounts", "role")
