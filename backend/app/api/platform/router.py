import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import get_current_platform_admin
from app.core.database import get_db
from app.schemas.platform import (
    ApproveRequestPayload,
    OrganizationDetail,
    OrganizationListItem,
    ReactivatePayload,
    RejectRequestPayload,
    SubscriptionRequestItem,
    SuspendPayload,
)

router = APIRouter(prefix="/platform", tags=["platform"])


@router.get("/organizations", response_model=list[OrganizationListItem])
async def list_organizations(
    current: uuid.UUID = Depends(get_current_platform_admin),
    db: AsyncSession = Depends(get_db),
) -> list[OrganizationListItem]:
    rows = (await db.execute(text("SELECT * FROM platform_list_organizations()"))).all()
    return [OrganizationListItem.model_validate(r._mapping) for r in rows]


@router.get("/organizations/{org_id}", response_model=OrganizationDetail)
async def get_organization(
    org_id: uuid.UUID,
    current: uuid.UUID = Depends(get_current_platform_admin),
    db: AsyncSession = Depends(get_db),
) -> OrganizationDetail:
    row = (
        await db.execute(
            text("SELECT * FROM platform_get_organization(:id)"),
            {"id": str(org_id)},
        )
    ).first()
    if not row:
        raise HTTPException(404, "Organização não encontrada.")
    return OrganizationDetail.model_validate(row._mapping)


@router.get("/subscription-requests", response_model=list[SubscriptionRequestItem])
async def list_requests(
    current: uuid.UUID = Depends(get_current_platform_admin),
    db: AsyncSession = Depends(get_db),
) -> list[SubscriptionRequestItem]:
    rows = (
        await db.execute(text("SELECT * FROM platform_list_subscription_requests()"))
    ).all()
    return [SubscriptionRequestItem.model_validate(r._mapping) for r in rows]


@router.post("/subscription-requests/{req_id}/approve", status_code=204)
async def approve_request(
    req_id: uuid.UUID,
    payload: ApproveRequestPayload,
    current: uuid.UUID = Depends(get_current_platform_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await db.execute(
            text("SELECT platform_approve_request(:req_id, :by, :period_end)"),
            {
                "req_id": str(req_id),
                "by": str(current),
                "period_end": payload.current_period_end,
            },
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(400, str(e))


@router.post("/subscription-requests/{req_id}/reject", status_code=204)
async def reject_request(
    req_id: uuid.UUID,
    payload: RejectRequestPayload,
    current: uuid.UUID = Depends(get_current_platform_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await db.execute(
            text("SELECT platform_reject_request(:req_id, :by, :notes)"),
            {"req_id": str(req_id), "by": str(current), "notes": payload.admin_notes},
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(400, str(e))


@router.post("/organizations/{org_id}/suspend", status_code=204)
async def suspend_org(
    org_id: uuid.UUID,
    payload: SuspendPayload,
    current: uuid.UUID = Depends(get_current_platform_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await db.execute(
            text("SELECT platform_suspend_org(:id, :reason, :by)"),
            {"id": str(org_id), "reason": payload.reason, "by": str(current)},
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(400, str(e))


@router.post("/organizations/{org_id}/reactivate", status_code=204)
async def reactivate_org(
    org_id: uuid.UUID,
    payload: ReactivatePayload,
    current: uuid.UUID = Depends(get_current_platform_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    try:
        await db.execute(
            text("SELECT platform_reactivate_org(:id, :reason, :by)"),
            {"id": str(org_id), "reason": payload.reason, "by": str(current)},
        )
        await db.commit()
    except Exception as e:
        await db.rollback()
        raise HTTPException(400, str(e))