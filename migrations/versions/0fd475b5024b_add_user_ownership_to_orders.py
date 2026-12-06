
"""add user ownership to orders

Revision ID: 0fd475b5024b
Revises: f9a6084b5ed4
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0fd475b5024b'
down_revision: Union[str, Sequence[str], None] = 'f9a6084b5ed4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'orders',
        sa.Column('user_id', sa.Integer(), nullable=True)
    )

    op.create_index(
        'ix_orders_user_id',
        'orders',
        ['user_id'],
        unique=False
    )

    op.create_foreign_key(
        'fk_orders_user_id_users',
        'orders',
        'users',
        ['user_id'],
        ['id']
    )


def downgrade() -> None:
    op.drop_constraint(
        'fk_orders_user_id_users',
        'orders',
        type_='foreignkey'
    )

    op.drop_index('ix_orders_user_id', table_name='orders')

    op.drop_column('orders', 'user_id')
