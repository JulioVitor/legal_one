"""platform login lookup

Revision ID: 0b34b0797a54
Revises: e6e5bfaca173
Create Date: 2026-12-03 21:48:38.672594

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0b34b0797a54'
down_revision: Union[str, None] = 'e6e5bfaca173'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_login_lookup(p_email TEXT)
        RETURNS TABLE (
            user_id UUID,
            user_name TEXT,
            password_hash TEXT,
            is_platform_admin BOOLEAN
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT u.id, u.name, u.password_hash, u.is_platform_admin
            FROM users u
            WHERE u.email = p_email
              AND u.is_active = true
              AND u.is_platform_admin = true
            LIMIT 1;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_login_lookup(TEXT) TO legalone_app;")


def downgrade() -> None:
    op.execute("REVOKE EXECUTE ON FUNCTION platform_login_lookup(TEXT) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_login_lookup(TEXT);")