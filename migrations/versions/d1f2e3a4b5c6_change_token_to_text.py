"""change token column to text type

Revision ID: d1f2e3a4b5c6
Revises: c497d76b284d
Create Date: 2025-12-13 19:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1f2e3a4b5c6'
down_revision: Union[str, None] = 'c497d76b284d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Change token column from VARCHAR(2000) to TEXT
    # PostgreSQL allows direct ALTER COLUMN TYPE
    op.alter_column(
        'task',
        'token',
        existing_type=sa.String(2000),
        type_=sa.Text(),
        existing_nullable=True,
    )


def downgrade() -> None:
    # Revert to VARCHAR(2000) - note: may truncate data!
    op.alter_column(
        'task',
        'token',
        existing_type=sa.Text(),
        type_=sa.String(2000),
        existing_nullable=True,
    )
