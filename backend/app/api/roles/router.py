# backend/app/api/roles/router.py
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.models.role import Permission, Role
from app.schemas.role import PermissionResponse, RoleResponse

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("", response_model=list[RoleResponse])
async def list_roles(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[RoleResponse]:
    """Lista papéis globais (organization_id IS NULL) + da organização."""
    stmt = (
        select(Role)
        .where(
            (Role.organization_id.is_(None))
            | (Role.organization_id == current.organization_id)
        )
        .options(selectinload(Role.permissions))
        .order_by(Role.name)
    )
    roles = (await db.execute(stmt)).scalars().all()
    return [RoleResponse.model_validate(r) for r in roles]


@router.get("/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RoleResponse:
    stmt = (
        select(Role)
        .where(
            Role.id == role_id,
            (Role.organization_id.is_(None))
            | (Role.organization_id == current.organization_id),
        )
        .options(selectinload(Role.permissions))
    )
    role = (await db.execute(stmt)).scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Papel não encontrado.")
    return RoleResponse.model_validate(role)


@router.get("/permissions/all", response_model=list[PermissionResponse])
async def list_permissions(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PermissionResponse]:
    """Catálogo completo de permissões (para a tela de papéis)."""
    perms = (
        await db.execute(select(Permission).order_by(Permission.code))
    ).scalars().all()
    return [PermissionResponse.model_validate(p) for p in perms]