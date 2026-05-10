"""Merge multiple heads

Revision ID: 10fb7618cc2b
Revises: b5c6d7e8f9a0, f2a3b4c5d6e7
Create Date: 2026-05-10 08:16:35.422668

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '10fb7618cc2b'
down_revision: Union[str, None] = ('b5c6d7e8f9a0', 'f2a3b4c5d6e7')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
