"""merge heads

Revision ID: 4ab411f705c4
Revises: 9cd4574724e3, f1a2b3c4d5e6
Create Date: 2026-05-08 23:55:38.758811

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4ab411f705c4'
down_revision: Union[str, None] = ('9cd4574724e3', 'f1a2b3c4d5e6')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
