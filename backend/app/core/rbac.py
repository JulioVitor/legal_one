# backend/app/core/rbac.py
"""
RBAC na aplicação (não no banco).

Uso nas rotas:
    @router.post("/", dependencies=[Depends(require_permission("clients:write"))])
    async def create_client(...): ...

A dependency:
1. Pega o `CurrentUser` (já validado pelo middleware/JWT).
2. Carrega a role do membership.
3. Verifica se a role tem a permissão.
4. 403 se não tiver.
"""
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.models.role import Permission, Role, RolePermission


def require_permission(permission_code: str):
    """
    Fábrica de dependency: verifica se o usuário atual tem a permissão.
    """

    async def _checker(
        current: CurrentUser = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> None:
        stmt = (
            select(Permission.id)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Role, Role.id == RolePermission.role_id)
            .join(
                # role do membership atual
                # (memberships.role_id → roles.id)
                # usamos subquery simples para não depender de relationship
                Role.__table__,
                Role.id == RolePermission.role_id,
            )
            .where(
                Permission.code == permission_code,
                Role.id.in_(
                    select(Role.id)
                    .select_from(Role)
                    .where(Role.id == RolePermission.role_id)
                ),
            )
        )
        # Simplificando: primeiro descobre o role_id do membership
        from app.models.membership import Membership

        role_id = (
            await db.execute(
                select(Membership.role_id).where(
                    Membership.id == current.membership_id
                )
            )
        ).scalar_one_or_none()

        if role_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Membership inválida.",
            )

        has = (
            await db.execute(
                select(Permission.id)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(
                    RolePermission.role_id == role_id,
                    Permission.code == permission_code,
                )
                .limit(1)
            )
        ).scalar_one_or_none()

        if has is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permissão negada: {permission_code}.",
            )

    return _checker

# backend/app/core/rbac.py (adicionar ao final)
async def check_permission(
    db: AsyncSession, current: CurrentUser, permission_code: str
) -> bool:
    """Versão programática (retorna bool) para uso dentro de rotas."""
    from app.models.membership import Membership
    from app.models.role import Permission, RolePermission

    has = (
        await db.execute(
            select(Permission.id)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Membership, Membership.role_id == RolePermission.role_id)
            .where(
                Membership.id == current.membership_id,
                Permission.code == permission_code,
            )
            .limit(1)
        )
    ).scalar_one_or_none()
    return has is not None