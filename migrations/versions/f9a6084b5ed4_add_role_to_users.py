
"""add role to users

Revision ID: f9a6084b5ed4
Revises: e54503222e08
Create Date: 2026-12-06 10:07:00.863370
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'f9a6084b5ed4'
down_revision: Union[str, Sequence[str], None] = 'e54503222e08'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column(
            'role',
            sa.String(length=20),
            nullable=False,
            server_default='customer'
        )
    )

    op.alter_column(
        'users',
        'role',
        server_default=None
    )


def downgrade() -> None:
    op.drop_column('users', 'role')
