"""add login lookup function

Revision ID: 95e6541c6a29
Revises: b1bd205124ba
Create Date: 2026-12-02 00:58:09.612328

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '95e6541c6a29'
down_revision: Union[str, None] = 'b1bd205124ba'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION login_lookup(p_email TEXT)
        RETURNS TABLE (
            user_id UUID,
            user_name TEXT,
            password_hash TEXT,
            is_active BOOLEAN,
            membership_id UUID,
            organization_id UUID,
            membership_status TEXT,
            org_status TEXT
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT
                u.id,
                u.name,
                u.password_hash,
                u.is_active,
                m.id,
                m.organization_id,
                m.status,
                o.status
            FROM users u
            JOIN memberships m ON m.user_id = u.id
            JOIN organizations o ON o.id = m.organization_id
            WHERE u.email = p_email
              AND u.is_active = true
              AND m.status = 'active'
              AND o.status = 'active'
            LIMIT 1;
        $$;
    """)

    # Permite que o legalone_app execute a função
    op.execute("GRANT EXECUTE ON FUNCTION login_lookup(TEXT) TO legalone_app;")


def downgrade() -> None:
    op.execute("REVOKE EXECUTE ON FUNCTION login_lookup(TEXT) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS login_lookup(TEXT);")