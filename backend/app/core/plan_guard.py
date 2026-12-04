"""
PlanGuard: cálculo do modo de acesso e imposição.

- resolve_access_mode(org, sub): retorna (mode, warnings, ctx)
- require_feature(feature): dependency que valida se o plano tem a feature
- require_limit(limit_key): dependency que valida se o limite foi atingido
- PlanGuardMiddleware: intercepta a requisição, calcula o modo, bloqueia escrita fora de 'full'
"""
import uuid
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.access_mode import get_access_mode, set_access_mode
from app.core.database import get_db
from app.core.tenant_context import get_current_org
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.plan import Plan
from app.models.subscription import Subscription


# ============================================================
# Resolução do modo
# ============================================================

def _now() -> datetime:
    return datetime.now(timezone.utc)


def resolve_access_mode(
    org: Organization | None,
    sub: Subscription | None,
    plan: Plan | None,
) -> tuple[str, list[str], dict]:
    """
    Retorna (mode, warnings, billing_ctx).

    Prioridade:
    1. suspended (org.status) — prevalece
    2. trialing / active / past_due / canceled / expired
    3. Default: full (org sem assinatura? não deveria acontecer na V1)
    """
    warnings: list[str] = []
    ctx = {
        "status": sub.status if sub else None,
        "plan_code": plan.code if plan else None,
        "plan_name": plan.name if plan else None,
        "trial_ends_at": sub.trial_ends_at.isoformat() if sub and sub.trial_ends_at else None,
        "current_period_end": sub.current_period_end.isoformat() if sub and sub.current_period_end else None,
    }

    if org is not None and org.status == "suspended":
        return "suspended", ["Organização suspensa."], ctx

    if sub is None:
        return "read_only", ["Assinatura ausente."], ctx

    now = _now()

    if sub.status == "trialing":
        if sub.trial_ends_at and now <= sub.trial_ends_at:
            days_left = (sub.trial_ends_at - now).days
            if days_left <= 3:
                warnings.append(f"Trial acaba em {days_left} dia(s).")
            return "full", warnings, ctx
        return "read_only", ["Trial expirado."], ctx

    if sub.status == "active":
        return "full", warnings, ctx

    if sub.status == "past_due":
        warnings.append("Pagamento em atraso.")
        return "full", warnings, ctx

    if sub.status == "canceled":
        if sub.current_period_end and now <= sub.current_period_end:
            warnings.append("Assinatura cancelada, mas ativa até o fim do período.")
            return "full", warnings, ctx
        return "read_only", ["Assinatura cancelada."], ctx

    if sub.status == "expired":
        return "read_only", ["Assinatura expirada."], ctx

    return "read_only", ["Estado de assinatura desconhecido."], ctx


# ============================================================
# Dependencies
# ============================================================

def require_feature(feature: str):
    async def _checker(db: AsyncSession = Depends(get_db)) -> None:
        org_id = get_current_org()
        if org_id is None:
            raise HTTPException(status_code=401, detail="Contexto de organização ausente.")

        row = (
            await db.execute(
                select(Plan.features)
                .join(Subscription, Subscription.plan_id == Plan.id)
                .where(Subscription.organization_id == org_id)
            )
        ).scalar_one_or_none()

        if row is None or feature not in row:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Recurso indisponível no plano atual: {feature}.",
            )

    return _checker


def require_limit(limit_key: str):
    async def _checker(db: AsyncSession = Depends(get_db)) -> None:
        org_id = get_current_org()
        if org_id is None:
            raise HTTPException(status_code=401, detail="Contexto de organização ausente.")

        row = (
            await db.execute(
                select(Plan.limits)
                .join(Subscription, Subscription.plan_id == Plan.id)
                .where(Subscription.organization_id == org_id)
            )
        ).scalar_one_or_none()

        if row is None:
            raise HTTPException(status_code=403, detail="Plano não encontrado.")

        limit = row.get(limit_key)
        if limit is None:
            return

        if limit_key == "max_users":
            count = (
                await db.execute(
                    select(func.count(Membership.id)).where(
                        Membership.organization_id == org_id,
                        Membership.status == "active",
                    )
                )
            ).scalar_one()
            if count >= limit:
                raise HTTPException(
                    status_code=403,
                    detail=f"Limite de usuários atingido ({limit}). Faça upgrade do plano.",
                )

    return _checker


# ============================================================
# Rotas que permitem escrita em read_only
# ============================================================

ALLOW_READ_ONLY_PATHS = [
    ("POST", "/api/billing/request"),
    ("POST", "/api/billing/request/"),  # com barra
]


def _is_allow_read_only(method: str, path: str) -> bool:
    for m, p in ALLOW_READ_ONLY_PATHS:
        if m != method:
            continue
        if path == p or path.startswith(p + "/"):
            return True
    return False


# ============================================================
# Middleware
# ============================================================

def _is_write_method(method: str) -> bool:
    return method in ("POST", "PUT", "PATCH", "DELETE")


class PlanGuardMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        public_prefixes = (
            "/api/health",
            "/api/auth/login",
            "/api/auth/refresh",
            "/api/auth/logout",
            "/api/auth/password",
            "/api/invitations/accept",
            "/api/docs",
            "/api/openapi.json",
        )
        if any(path.startswith(p) for p in public_prefixes):
            return await call_next(request)

        org_id = get_current_org()
        if org_id is None:
            return await call_next(request)

        # Calcula o modo (a cada requisição, sem cache)
        from app.core.database import AsyncSessionLocal

        async with AsyncSessionLocal() as session:
            org = (await session.execute(
                select(Organization).where(Organization.id == org_id)
            )).scalar_one_or_none()
            sub = (await session.execute(
                select(Subscription).where(Subscription.organization_id == org_id)
            )).scalar_one_or_none()
            plan = None
            if sub is not None:
                plan = (await session.execute(
                    select(Plan).where(Plan.id == sub.plan_id)
                )).scalar_one_or_none()

        mode, warnings, ctx = resolve_access_mode(org, sub, plan)
        set_access_mode(mode, warnings, ctx)

        if _is_write_method(request.method) and mode != "full":
            if not _is_allow_read_only(request.method, path):
                code = "ORGANIZATION_SUSPENDED" if mode == "suspended" else "SUBSCRIPTION_READ_ONLY"
                message = (
                    "Organização suspensa." if mode == "suspended"
                    else "Assinatura em modo somente leitura. Faça upgrade para continuar."
                )
                return JSONResponse(
                    status_code=403,
                    content={"detail": message, "code": code},
                )

        return await call_next(request)


# ============================================================
# Decorator (opcional, mantido por compatibilidade)
# ============================================================

def allow_read_only(func):
    """Decorator que marca a rota como permitida em read_only.
    (O middleware usa ALLOW_READ_ONLY_PATHS, mas o decorator fica por compatibilidade.)
    """
    func.allow_read_only = True
    return func