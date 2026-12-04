import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.core.rbac import require_permission
from app.core.security import hash_password
from app.models.invitation import Invitation
from app.models.organization import Organization
from app.models.role import Role
from app.models.user import User
from app.schemas.invitation import (
    InvitationAccept,
    InvitationAcceptResponse,
    InvitationCreate,
    InvitationResponse,
)

router = APIRouter(prefix="/invitations", tags=["invitations"])

INVITATION_TTL_DAYS = 7


def _build_invite_url(request: Request, token: uuid.UUID) -> str:
    base = str(request.base_url).rstrip("/")
    return f"{base}/invitations/accept?token={token}"


@router.post("", response_model=InvitationResponse, status_code=201)
async def create_invitation(
    payload: InvitationCreate,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> InvitationResponse:
    role = (
        await db.execute(
            select(Role).where(
                Role.id == payload.role_id,
                (Role.organization_id.is_(None))
                | (Role.organization_id == current.organization_id),
            )
        )
    ).scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=400, detail="Papel inválido.")

    existing_user = (
        await db.execute(
            select(User).where(
                User.email == payload.email, User.is_active.is_(True)
            )
        )
    ).scalar_one_or_none()
    if existing_user:
        raise HTTPException(status_code=409, detail="E-mail já cadastrado.")

    existing_inv = (
        await db.execute(
            select(Invitation).where(
                Invitation.organization_id == current.organization_id,
                Invitation.email == payload.email,
                Invitation.status == "pending",
            )
        )
    ).scalar_one_or_none()
    if existing_inv:
        raise HTTPException(
            status_code=409, detail="Já existe convite pendente para este e-mail."
        )

    inv = Invitation(
        organization_id=current.organization_id,
        email=payload.email,
        role_id=payload.role_id,
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(days=INVITATION_TTL_DAYS),
        invited_by_id=current.user_id,
    )
    db.add(inv)
    await db.commit()
    await db.refresh(inv)

    return InvitationResponse(
        id=inv.id,
        email=inv.email,
        role_id=inv.role_id,
        status=inv.status,
        expires_at=inv.expires_at,
        created_at=inv.created_at,
        invite_url=_build_invite_url(request, inv.token),
    )


@router.get("", response_model=list[InvitationResponse])
async def list_invitations(
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> list[InvitationResponse]:
    stmt = (
        select(Invitation)
        .where(
            Invitation.organization_id == current.organization_id,
            Invitation.status == "pending",
        )
        .order_by(Invitation.created_at.desc())
    )
    invs = (await db.execute(stmt)).scalars().all()
    return [InvitationResponse.model_validate(i) for i in invs]


@router.post("/{invitation_id}/revoke", status_code=204)
async def revoke_invitation(
    invitation_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> None:
    inv = (
        await db.execute(
            select(Invitation).where(
                Invitation.id == invitation_id,
                Invitation.organization_id == current.organization_id,
                Invitation.status == "pending",
            )
        )
    ).scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Convite não encontrado.")
    inv.status = "revoked"
    await db.commit()


@router.post("/accept", response_model=InvitationAcceptResponse)
async def accept_invitation(
    payload: InvitationAccept,
    db: AsyncSession = Depends(get_db),
) -> InvitationAcceptResponse:
    """
    Rota PÚBLICA. O convidado define a senha.
    Usa a função SQL SECURITY DEFINER accept_invitation, que ignora a RLS.
    """
    from sqlalchemy import text

    row = (
        await db.execute(
            text(
                "SELECT * FROM accept_invitation(:token, :name, :password_hash)"
            ),
            {
                "token": str(payload.token),
                "name": payload.name,
                "password_hash": hash_password(payload.password),
            },
        )
    ).first()

    if row is None:
        raise HTTPException(
            status_code=404, detail="Convite inválido, expirado ou revogado."
        )
        
    await db.commit()
    
    return InvitationAcceptResponse(
        message="Convite aceito. Faça login.",
        email=row[0],
        organization_name=row[1],
    )