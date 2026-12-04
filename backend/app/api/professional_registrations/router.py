import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.core.rbac import check_permission
from app.models.membership import Membership
from app.models.professional_registration import ProfessionalRegistration
from app.schemas.professional_registration import (
    ProfessionalRegistrationCreate,
    ProfessionalRegistrationResponse,
    ProfessionalRegistrationUpdate,
)

router = APIRouter(
    prefix="/users/{user_id}/professional-registrations",
    tags=["professional-registrations"],
)


async def _check_user_in_org(db, user_id, org_id) -> None:
    exists = (
        await db.execute(
            select(Membership.id).where(
                Membership.user_id == user_id,
                Membership.organization_id == org_id,
            )
        )
    ).scalar_one_or_none()
    if not exists:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")


async def _ensure_can_edit(db, current: CurrentUser, user_id: uuid.UUID) -> None:
    """Só o próprio ou quem tem users:manage pode editar."""
    if user_id != current.user_id:
        if not await check_permission(db, current, "users:manage"):
            raise HTTPException(status_code=403, detail="Permissão negada.")


@router.get("", response_model=list[ProfessionalRegistrationResponse])
async def list_registrations(
    user_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ProfessionalRegistrationResponse]:
    await _check_user_in_org(db, user_id, current.organization_id)
    regs = (
        await db.execute(
            select(ProfessionalRegistration)
            .where(ProfessionalRegistration.user_id == user_id)
            .order_by(
                ProfessionalRegistration.is_primary.desc(),
                ProfessionalRegistration.created_at,
            )
        )
    ).scalars().all()
    return [ProfessionalRegistrationResponse.model_validate(r) for r in regs]


@router.post("", response_model=ProfessionalRegistrationResponse, status_code=201)
async def create_registration(
    user_id: uuid.UUID,
    payload: ProfessionalRegistrationCreate,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfessionalRegistrationResponse:
    await _ensure_can_edit(db, current, user_id)
    await _check_user_in_org(db, user_id, current.organization_id)

    if payload.is_primary:
        await db.execute(
            update(ProfessionalRegistration)
            .where(ProfessionalRegistration.user_id == user_id)
            .values(is_primary=False)
        )

    reg = ProfessionalRegistration(
        user_id=user_id,
        type=payload.type,
        number=payload.number,
        state=payload.state,
        is_primary=payload.is_primary,
        status="active",
    )
    db.add(reg)
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Já existe inscrição com esse tipo/número/UF.",
        )
    await db.refresh(reg)
    return ProfessionalRegistrationResponse.model_validate(reg)


@router.patch("/{reg_id}", response_model=ProfessionalRegistrationResponse)
async def update_registration(
    user_id: uuid.UUID,
    reg_id: uuid.UUID,
    payload: ProfessionalRegistrationUpdate,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProfessionalRegistrationResponse:
    await _ensure_can_edit(db, current, user_id)
    await _check_user_in_org(db, user_id, current.organization_id)

    reg = (
        await db.execute(
            select(ProfessionalRegistration).where(
                ProfessionalRegistration.id == reg_id,
                ProfessionalRegistration.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if not reg:
        raise HTTPException(status_code=404, detail="Inscrição não encontrada.")

    if payload.is_primary is True:
        await db.execute(
            update(ProfessionalRegistration)
            .where(
                ProfessionalRegistration.user_id == user_id,
                ProfessionalRegistration.id != reg_id,
            )
            .values(is_primary=False)
        )

    if payload.number is not None:
        reg.number = payload.number
    if payload.state is not None:
        reg.state = payload.state
    if payload.is_primary is not None:
        reg.is_primary = payload.is_primary
    if payload.status is not None:
        reg.status = payload.status

    await db.commit()
    await db.refresh(reg)
    return ProfessionalRegistrationResponse.model_validate(reg)


@router.delete("/{reg_id}", status_code=204)
async def delete_registration(
    user_id: uuid.UUID,
    reg_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    await _ensure_can_edit(db, current, user_id)
    await _check_user_in_org(db, user_id, current.organization_id)

    reg = (
        await db.execute(
            select(ProfessionalRegistration).where(
                ProfessionalRegistration.id == reg_id,
                ProfessionalRegistration.user_id == user_id,
            )
        )
    ).scalar_one_or_none()
    if not reg:
        raise HTTPException(status_code=404, detail="Inscrição não encontrada.")

    await db.delete(reg)
    await db.commit()