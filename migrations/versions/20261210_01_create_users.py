"""Create users

Revision ID: 20261210_01
Revises: 2d5eeb4e538b
"""
from alembic import op
import sqlalchemy as sa


revision = '20261210_01'
down_revision = '2d5eeb4e538b'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('username', sa.String(20), nullable=False, unique=True),
        sa.Column('email', sa.String(254), nullable=False, unique=True),
        sa.Column('password', sa.String(255), nullable=False)
    )


def downgrade():
    op.drop_table('users')
