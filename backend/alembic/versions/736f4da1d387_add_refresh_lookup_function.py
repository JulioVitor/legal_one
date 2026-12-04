"""add refresh lookup function

Revision ID: 736f4da1d387
Revises: 9b2753978885
Create Date: 2026-12-02 01:08:36.544126

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '736f4da1d387'
down_revision: Union[str, None] = '9b2753978885'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION refresh_lookup(p_membership_id UUID)
        RETURNS TABLE (user_id UUID, organization_id UUID)
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT m.user_id, m.organization_id
            FROM memberships m
            WHERE m.id = p_membership_id;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION refresh_lookup(UUID) TO legalone_app;")


def downgrade() -> None:
    op.execute("REVOKE EXECUTE ON FUNCTION refresh_lookup(UUID) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS refresh_lookup(UUID);")