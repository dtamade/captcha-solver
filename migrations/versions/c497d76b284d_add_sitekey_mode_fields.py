"""add_sitekey_mode_fields

Revision ID: c497d76b284d
Revises: 
Create Date: 2025-12-13 20:01:50.565993

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c497d76b284d'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 只添加新列（SQLite 不支持 ALTER COLUMN）
    op.add_column('task', sa.Column('website_domain', sa.String(length=500), nullable=True))
    op.add_column('task', sa.Column('is_enterprise', sa.Boolean(), nullable=True, server_default='0'))


def downgrade() -> None:
    op.drop_column('task', 'is_enterprise')
    op.drop_column('task', 'website_domain')
