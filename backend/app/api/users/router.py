import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.core.rbac import require_permission
from app.models.membership import Membership
from app.models.professional_registration import ProfessionalRegistration
from app.models.role import Role
from app.models.user import User
from app.schemas.professional_registration import ProfessionalRegistrationResponse
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


async def _build_user_response(db, user, membership, role):
    regs = (
        await db.execute(
            select(ProfessionalRegistration).where(
                ProfessionalRegistration.user_id == user.id
            )
        )
    ).scalars().all()
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        is_active=user.is_active,
        membership_id=membership.id,
        role_id=membership.role_id,
        role_name=role.name,
        professional_registrations=[
            ProfessionalRegistrationResponse.model_validate(r) for r in regs
        ],
    )


@router.get("", response_model=list[UserResponse])
async def list_users(
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> list[UserResponse]:
    stmt = (
        select(User, Membership, Role)
        .join(Membership, Membership.user_id == User.id)
        .join(Role, Role.id == Membership.role_id)
        .where(Membership.organization_id == current.organization_id)
        .order_by(User.name)
    )
    rows = (await db.execute(stmt)).all()
    return [await _build_user_response(db, u, m, r) for u, m, r in rows]


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    stmt = (
        select(User, Membership, Role)
        .join(Membership, Membership.user_id == User.id)
        .join(Role, Role.id == Membership.role_id)
        .where(
            User.id == user_id,
            Membership.organization_id == current.organization_id,
        )
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    return await _build_user_response(db, *row)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    stmt = (
        select(User, Membership, Role)
        .join(Membership, Membership.user_id == User.id)
        .join(Role, Role.id == Membership.role_id)
        .where(
            User.id == user_id,
            Membership.organization_id == current.organization_id,
        )
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")

    user, membership, role = row

    if payload.name is not None:
        user.name = payload.name
    if payload.role_id is not None:
        new_role = (
            await db.execute(
                select(Role).where(
                    Role.id == payload.role_id,
                    (Role.organization_id.is_(None))
                    | (Role.organization_id == current.organization_id),
                )
            )
        ).scalar_one_or_none()
        if not new_role:
            raise HTTPException(status_code=400, detail="Papel inválido.")
        membership.role_id = payload.role_id
        role = new_role
    if payload.is_active is not None:
        if user.id == current.user_id and not payload.is_active:
            raise HTTPException(
                status_code=400, detail="Não é possível desativar a si mesmo."
            )
        user.is_active = payload.is_active

    await db.commit()
    return await _build_user_response(db, user, membership, role)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_user(
    user_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    _=Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
) -> None:
    if user_id == current.user_id:
        raise HTTPException(
            status_code=400, detail="Não é possível desativar a si mesmo."
        )
    stmt = (
        select(User, Membership)
        .join(Membership, Membership.user_id == User.id)
        .where(
            User.id == user_id,
            Membership.organization_id == current.organization_id,
        )
    )
    row = (await db.execute(stmt)).first()
    if not row:
        raise HTTPException(status_code=404, detail="Usuário não encontrado.")
    user, membership = row
    user.is_active = False
    membership.status = "inactive"
    await db.commit()