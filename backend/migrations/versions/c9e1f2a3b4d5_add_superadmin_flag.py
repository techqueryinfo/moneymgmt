"""add is_superadmin flag to users

Revision ID: c9e1f2a3b4d5
Revises: b49021defb30
Create Date: 2026-12-04 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = 'c9e1f2a3b4d5'
down_revision = 'b49021defb30'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('is_superadmin', sa.Boolean(), nullable=False, server_default='false'))


def downgrade() -> None:
    op.drop_column('users', 'is_superadmin')
