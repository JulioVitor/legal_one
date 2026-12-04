"""refresh tokens platform support

Revision ID: e6e5bfaca173
Revises: 03f886d837fe
Create Date: 2026-12-03 21:47:40.738832

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e6e5bfaca173'
down_revision: Union[str, None] = '03f886d837fe'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1) Torna membership_id nullable
    op.alter_column('refresh_tokens', 'membership_id', nullable=True)

    # 2) Adiciona user_id (nullable)
    op.add_column('refresh_tokens', sa.Column('user_id', sa.UUID(), nullable=True))

    # 3) FK de user_id para users
    op.create_foreign_key(
        'fk_refresh_tokens_user_id_users',
        'refresh_tokens', 'users',
        ['user_id'], ['id'],
        ondelete='CASCADE',
    )

    # 4) Índice em user_id
    op.create_index('ix_refresh_tokens_user_id', 'refresh_tokens', ['user_id'])

    # 5) Constraint: um dos dois deve estar preenchido
    op.create_check_constraint(
        'ck_refresh_tokens_subject',
        'refresh_tokens',
        '(membership_id IS NOT NULL) OR (user_id IS NOT NULL)',
    )


def downgrade() -> None:
    op.drop_constraint('ck_refresh_tokens_subject', 'refresh_tokens', type_='check')
    op.drop_index('ix_refresh_tokens_user_id', table_name='refresh_tokens')
    op.drop_constraint('fk_refresh_tokens_user_id_users', 'refresh_tokens', type_='foreignkey')
    op.drop_column('refresh_tokens', 'user_id')