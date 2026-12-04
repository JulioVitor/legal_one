"""fix accept_invitation ambiguous email

Revision ID: b510ead2a321
Revises: b699e9117e80
Create Date: 2026-12-02 23:08:31.083527

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b510ead2a321'
down_revision: Union[str, None] = 'b699e9117e80'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS accept_invitation(UUID, TEXT, TEXT);")
    op.execute("""
        CREATE OR REPLACE FUNCTION accept_invitation(
            p_token UUID,
            p_name TEXT,
            p_password_hash TEXT
        )
        RETURNS TABLE (out_email TEXT, organization_name TEXT)
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_invitation invitations%ROWTYPE;
            v_user_id UUID;
            v_org_name TEXT;
        BEGIN
            SELECT * INTO v_invitation
            FROM invitations
            WHERE token = p_token
              AND status = 'pending'
              AND expires_at > now()
            FOR UPDATE;

            IF NOT FOUND THEN
                RETURN;
            END IF;

            -- Qualifica a coluna com o nome da tabela para evitar ambiguidade
            SELECT id INTO v_user_id
            FROM users
            WHERE users.email = v_invitation.email;

            IF NOT FOUND THEN
                INSERT INTO users (id, email, name, password_hash, is_active)
                VALUES (gen_random_uuid(), v_invitation.email, p_name, p_password_hash, true)
                RETURNING id INTO v_user_id;
            ELSE
                UPDATE users
                SET name = p_name, password_hash = p_password_hash, is_active = true
                WHERE users.id = v_user_id;
            END IF;

            INSERT INTO memberships (id, organization_id, user_id, role_id, status)
            VALUES (gen_random_uuid(), v_invitation.organization_id, v_user_id, v_invitation.role_id, 'active')
            ON CONFLICT (organization_id, user_id) DO UPDATE
            SET role_id = EXCLUDED.role_id, status = 'active';

            UPDATE invitations
            SET status = 'accepted', accepted_at = now()
            WHERE invitations.id = v_invitation.id;

            SELECT name INTO v_org_name
            FROM organizations
            WHERE organizations.id = v_invitation.organization_id;

            RETURN QUERY SELECT v_invitation.email, v_org_name;
        END;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION accept_invitation(UUID, TEXT, TEXT) TO legalone_app;")


def downgrade() -> None:
    op.execute("REVOKE EXECUTE ON FUNCTION accept_invitation(UUID, TEXT, TEXT) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS accept_invitation(UUID, TEXT, TEXT);")