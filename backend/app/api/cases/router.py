import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.core.rbac import require_permission
from app.models.case_history import CaseHistory
from app.models.client import Client
from app.models.legal_case import LegalCase
from app.schemas.legal_case import (
    CaseCreate,
    CaseHistoryResponse,
    CaseResponse,
    CaseUpdate,
)

router = APIRouter(prefix="/cases", tags=["cases"])


@router.get("", response_model=list[CaseResponse])
async def list_cases(
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("cases:read")),
    db: AsyncSession = Depends(get_db),
) -> list[CaseResponse]:
    cases = (
        await db.execute(
            select(LegalCase)
            .where(LegalCase.organization_id == current.organization_id)
            .order_by(LegalCase.created_at.desc())
        )
    ).scalars().all()
    return [CaseResponse.model_validate(c) for c in cases]


@router.get("/{case_id}", response_model=CaseResponse)
async def get_case(
    case_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("cases:read")),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    case = (
        await db.execute(
            select(LegalCase).where(
                LegalCase.id == case_id,
                LegalCase.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not case:
        raise HTTPException(404, "Processo não encontrado.")
    return CaseResponse.model_validate(case)


@router.post("", response_model=CaseResponse, status_code=201)
async def create_case(
    payload: CaseCreate,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("cases:write")),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    # Verifica se o cliente é da org
    client = (
        await db.execute(
            select(Client.id).where(
                Client.id == payload.client_id,
                Client.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not client:
        raise HTTPException(400, "Cliente inválido.")

    case = LegalCase(
        organization_id=current.organization_id,
        client_id=payload.client_id,
        number=payload.number,
        title=payload.title,
        court=payload.court,
        status=payload.status,
        value=payload.value,
        started_at=payload.started_at,
        description=payload.description,
    )
    db.add(case)
    await db.flush()

    # Registra no histórico
    history = CaseHistory(
        organization_id=current.organization_id,
        case_id=case.id,
        action="created",
        description=f"Processo criado: {case.title}",
        changed_by=current.user_id,
    )
    db.add(history)

    await db.commit()
    await db.refresh(case)
    return CaseResponse.model_validate(case)


@router.patch("/{case_id}", response_model=CaseResponse)
async def update_case(
    case_id: uuid.UUID,
    payload: CaseUpdate,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("cases:write")),
    db: AsyncSession = Depends(get_db),
) -> CaseResponse:
    case = (
        await db.execute(
            select(LegalCase).where(
                LegalCase.id == case_id,
                LegalCase.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not case:
        raise HTTPException(404, "Processo não encontrado.")

    old_status = case.status
    for field in ("title", "court", "status", "value", "closed_at", "description"):
        value = getattr(payload, field)
        if value is not None:
            setattr(case, field, value)

    # Registra no histórico se o status mudou
    if payload.status is not None and payload.status != old_status:
        history = CaseHistory(
            organization_id=current.organization_id,
            case_id=case.id,
            action="status_changed",
            description=f"Status alterado de '{old_status}' para '{payload.status}'",
            changed_by=current.user_id,
        )
        db.add(history)

    await db.commit()
    await db.refresh(case)
    return CaseResponse.model_validate(case)


@router.delete("/{case_id}", status_code=204)
async def delete_case(
    case_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("cases:delete")),
    db: AsyncSession = Depends(get_db),
) -> None:
    case = (
        await db.execute(
            select(LegalCase).where(
                LegalCase.id == case_id,
                LegalCase.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not case:
        raise HTTPException(404, "Processo não encontrado.")
    case.status = "archived"
    await db.commit()


@router.get("/{case_id}/history", response_model=list[CaseHistoryResponse])
async def get_case_history(
    case_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("cases:read")),
    db: AsyncSession = Depends(get_db),
) -> list[CaseHistoryResponse]:
    case = (
        await db.execute(
            select(LegalCase.id).where(
                LegalCase.id == case_id,
                LegalCase.organization_id == current.organization_id,
            )
        )
    ).scalar_one_or_none()
    if not case:
        raise HTTPException(404, "Processo não encontrado.")

    history = (
        await db.execute(
            select(CaseHistory)
            .where(CaseHistory.case_id == case_id)
            .order_by(CaseHistory.created_at.desc())
        )
    ).scalars().all()
    return [CaseHistoryResponse.model_validate(h) for h in history]