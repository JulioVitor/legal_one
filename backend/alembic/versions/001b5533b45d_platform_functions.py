"""platform functions

Revision ID: 001b5533b45d
Revises: 0b34b0797a54
Create Date: 2026-12-03 21:49:14.420591

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001b5533b45d'
down_revision: Union[str, None] = '0b34b0797a54'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ============================================================
    # platform_list_organizations
    # ============================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_list_organizations()
        RETURNS TABLE (
            id UUID,
            name TEXT,
            slug TEXT,
            status TEXT,
            plan_name TEXT,
            subscription_status TEXT,
            trial_ends_at TIMESTAMPTZ,
            users_count BIGINT
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT
                o.id,
                o.name,
                o.slug,
                o.status,
                p.name AS plan_name,
                s.status AS subscription_status,
                s.trial_ends_at,
                (SELECT COUNT(*) FROM memberships m
                 WHERE m.organization_id = o.id AND m.status = 'active') AS users_count
            FROM organizations o
            LEFT JOIN subscriptions s ON s.organization_id = o.id
            LEFT JOIN plans p ON p.id = s.plan_id
            ORDER BY o.created_at DESC;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_list_organizations() TO legalone_app;")

    # ============================================================
    # platform_get_organization
    # ============================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_get_organization(p_id UUID)
        RETURNS TABLE (
            id UUID,
            name TEXT,
            slug TEXT,
            status TEXT,
            plan_name TEXT,
            plan_code TEXT,
            subscription_status TEXT,
            trial_ends_at TIMESTAMPTZ,
            current_period_end TIMESTAMPTZ,
            storage_used_bytes BIGINT,
            users_count BIGINT
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT
                o.id,
                o.name,
                o.slug,
                o.status,
                p.name AS plan_name,
                p.code AS plan_code,
                s.status AS subscription_status,
                s.trial_ends_at,
                s.current_period_end,
                o.storage_used_bytes,
                (SELECT COUNT(*) FROM memberships m
                 WHERE m.organization_id = o.id AND m.status = 'active') AS users_count
            FROM organizations o
            LEFT JOIN subscriptions s ON s.organization_id = o.id
            LEFT JOIN plans p ON p.id = s.plan_id
            WHERE o.id = p_id;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_get_organization(UUID) TO legalone_app;")

    # ============================================================
    # platform_list_subscription_requests
    # ============================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_list_subscription_requests()
        RETURNS TABLE (
            id UUID,
            organization_name TEXT,
            plan_name TEXT,
            status TEXT,
            requested_at TIMESTAMPTZ,
            admin_notes TEXT
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public
        AS $$
            SELECT
                r.id,
                o.name AS organization_name,
                p.name AS plan_name,
                r.status,
                r.requested_at,
                r.admin_notes
            FROM subscription_requests r
            JOIN organizations o ON o.id = r.organization_id
            JOIN plans p ON p.id = r.plan_id
            ORDER BY r.requested_at DESC;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_list_subscription_requests() TO legalone_app;")

    # ============================================================
    # platform_approve_request
    # ============================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_approve_request(
            p_request_id UUID,
            p_resolved_by UUID,
            p_current_period_end TIMESTAMPTZ
        )
        RETURNS VOID
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_req subscription_requests%ROWTYPE;
        BEGIN
            SELECT * INTO v_req
            FROM subscription_requests
            WHERE id = p_request_id AND status = 'pending'
            FOR UPDATE;

            IF NOT FOUND THEN
                RAISE EXCEPTION 'Solicitação não encontrada ou já resolvida.';
            END IF;

            -- Atualiza assinatura
            UPDATE subscriptions
            SET plan_id = v_req.plan_id,
                status = 'active',
                started_at = now(),
                trial_ends_at = NULL,
                current_period_end = p_current_period_end,
                activated_by = p_resolved_by
            WHERE organization_id = v_req.organization_id;

            -- Marca solicitação
            UPDATE subscription_requests
            SET status = 'approved',
                resolved_by = p_resolved_by,
                resolved_at = now()
            WHERE id = p_request_id;
        END;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_approve_request(UUID, UUID, TIMESTAMPTZ) TO legalone_app;")

    # ============================================================
    # platform_reject_request
    # ============================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_reject_request(
            p_request_id UUID,
            p_resolved_by UUID,
            p_notes TEXT
        )
        RETURNS VOID
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            UPDATE subscription_requests
            SET status = 'rejected',
                resolved_by = p_resolved_by,
                resolved_at = now(),
                admin_notes = p_notes
            WHERE id = p_request_id AND status = 'pending';

            IF NOT FOUND THEN
                RAISE EXCEPTION 'Solicitação não encontrada ou já resolvida.';
            END IF;
        END;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_reject_request(UUID, UUID, TEXT) TO legalone_app;")

    # ============================================================
    # platform_suspend_org
    # ============================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_suspend_org(
            p_org_id UUID,
            p_reason TEXT,
            p_suspended_by UUID
        )
        RETURNS VOID
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        BEGIN
            IF p_reason IS NULL OR length(trim(p_reason)) = 0 THEN
                RAISE EXCEPTION 'Motivo é obrigatório.';
            END IF;

            INSERT INTO organization_suspensions
                (id, organization_id, reason, suspended_by, suspended_at)
            VALUES
                (gen_random_uuid(), p_org_id, p_reason, p_suspended_by, now());

            UPDATE organizations
            SET status = 'suspended'
            WHERE id = p_org_id;
        END;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_suspend_org(UUID, TEXT, UUID) TO legalone_app;")

    # ============================================================
    # platform_reactivate_org
    # ============================================================
    op.execute("""
        CREATE OR REPLACE FUNCTION platform_reactivate_org(
            p_org_id UUID,
            p_reason TEXT,
            p_lifted_by UUID
        )
        RETURNS VOID
        LANGUAGE plpgsql
        SECURITY DEFINER
        SET search_path = public
        AS $$
        DECLARE
            v_suspension_id UUID;
        BEGIN
            -- Pega a suspensão aberta (lifted_at NULL)
            SELECT id INTO v_suspension_id
            FROM organization_suspensions
            WHERE organization_id = p_org_id AND lifted_at IS NULL
            ORDER BY suspended_at DESC
            LIMIT 1;

            IF v_suspension_id IS NULL THEN
                RAISE EXCEPTION 'Não há suspensão ativa para esta organização.';
            END IF;

            UPDATE organization_suspensions
            SET lifted_by = p_lifted_by,
                lifted_at = now(),
                lift_reason = p_reason
            WHERE id = v_suspension_id;

            UPDATE organizations
            SET status = 'active'
            WHERE id = p_org_id;
        END;
        $$;
    """)
    op.execute("GRANT EXECUTE ON FUNCTION platform_reactivate_org(UUID, TEXT, UUID) TO legalone_app;")


def downgrade() -> None:
    op.execute("REVOKE EXECUTE ON FUNCTION platform_reactivate_org(UUID, TEXT, UUID) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_reactivate_org(UUID, TEXT, UUID);")
    op.execute("REVOKE EXECUTE ON FUNCTION platform_suspend_org(UUID, TEXT, UUID) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_suspend_org(UUID, TEXT, UUID);")
    op.execute("REVOKE EXECUTE ON FUNCTION platform_reject_request(UUID, UUID, TEXT) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_reject_request(UUID, UUID, TEXT);")
    op.execute("REVOKE EXECUTE ON FUNCTION platform_approve_request(UUID, UUID, TIMESTAMPTZ) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_approve_request(UUID, UUID, TIMESTAMPTZ);")
    op.execute("REVOKE EXECUTE ON FUNCTION platform_list_subscription_requests() FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_list_subscription_requests();")
    op.execute("REVOKE EXECUTE ON FUNCTION platform_get_organization(UUID) FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_get_organization(UUID);")
    op.execute("REVOKE EXECUTE ON FUNCTION platform_list_organizations() FROM legalone_app;")
    op.execute("DROP FUNCTION IF EXISTS platform_list_organizations();")