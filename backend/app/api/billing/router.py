# backend/app/api/billing/router.py
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.core.plan_guard import allow_read_only
from app.core.rbac import require_permission
from app.models.organization import Organization
from app.models.plan import Plan
from app.models.subscription import Subscription
from app.models.subscription_request import SubscriptionRequest
from app.schemas.billing import (
    PlanResponse,
    SubscriptionResponse,
    SubscriptionRequestCreate,
    SubscriptionRequestResponse,
)

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/plans", response_model=list[PlanResponse])
async def list_plans(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PlanResponse]:
    """Lista planos ativos (catálogo global)."""
    plans = (
        await db.execute(
            select(Plan).where(Plan.is_active.is_(True)).order_by(Plan.price_brl)
        )
    ).scalars().all()
    return [PlanResponse.model_validate(p) for p in plans]


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionResponse:
    """Retorna a assinatura atual da organização + avisos."""
    from app.core.access_mode import get_access_warnings, get_billing_context

    sub = (
        await db.execute(
            select(Subscription, Plan)
            .join(Plan, Plan.id == Subscription.plan_id)
            .where(Subscription.organization_id == current.organization_id)
        )
    ).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Assinatura não encontrada.")

    subscription, plan = sub
    return SubscriptionResponse(
        status=subscription.status,
        plan_code=plan.code,
        plan_name=plan.name,
        trial_ends_at=subscription.trial_ends_at,
        current_period_end=subscription.current_period_end,
        warnings=get_access_warnings(),
    )


@router.post("/request", response_model=SubscriptionRequestResponse, status_code=201)
@allow_read_only
async def create_request(
    payload: SubscriptionRequestCreate,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("billing:request")),
    db: AsyncSession = Depends(get_db),
) -> SubscriptionRequestResponse:
    """Solicita contratação de plano (não libera nada)."""
    # Verifica se já existe solicitação pending
    existing = (
        await db.execute(
            select(SubscriptionRequest).where(
                SubscriptionRequest.organization_id == current.organization_id,
                SubscriptionRequest.status == "pending",
            )
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Já existe uma solicitação pendente.",
        )

    plan = (
        await db.execute(
            select(Plan).where(Plan.id == payload.plan_id, Plan.is_active.is_(True))
        )
    ).scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=400, detail="Plano inválido.")

    req = SubscriptionRequest(
        organization_id=current.organization_id,
        plan_id=payload.plan_id,
        requested_by=current.user_id,
        requested_at=datetime.now(timezone.utc),
        status="pending",
    )
    db.add(req)
    await db.commit()
    await db.refresh(req)

    return SubscriptionRequestResponse(
        id=req.id,
        plan_id=req.plan_id,
        plan_name=plan.name,
        status=req.status,
        requested_at=req.requested_at,
    )


@router.post("/request/{request_id}/cancel", status_code=204)
async def cancel_request(
    request_id: str,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("billing:request")),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Cancela uma solicitação pendente."""
    req = (
        await db.execute(
            select(SubscriptionRequest).where(
                SubscriptionRequest.id == request_id,
                SubscriptionRequest.organization_id == current.organization_id,
                SubscriptionRequest.status == "pending",
            )
        )
    ).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Solicitação não encontrada.")
    req.status = "canceled"
    await db.commit()