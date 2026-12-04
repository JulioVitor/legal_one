# backend/app/core/auth_dependencies.py
"""
Dependencies de autenticação para rotas protegidas.
"""
import uuid
from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status


@dataclass
class CurrentUser:
    user_id: uuid.UUID
    organization_id: uuid.UUID
    membership_id: uuid.UUID


async def get_current_user(request: Request) -> CurrentUser:
    """
    Extrai o usuário do request.state (setado pelo TenantContextMiddleware).
    Se o token não estava presente ou era inválido, retorna 401.
    """
    user_id = getattr(request.state, "user_id", None)
    organization_id = getattr(request.state, "organization_id", None)
    membership_id = getattr(request.state, "membership_id", None)

    if not (user_id and organization_id and membership_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação necessária.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentUser(
        user_id=user_id,
        organization_id=organization_id,
        membership_id=membership_id,
    )
    
    
# backend/app/core/auth_dependencies.py (adicionar)

async def get_current_platform_admin(request: Request) -> uuid.UUID:
    user_id = getattr(request.state, "user_id", None)
    is_platform = getattr(request.state, "is_platform_admin", False)
    if not user_id or not is_platform:
        raise HTTPException(
            status_code=403,
            detail="Acesso restrito a administradores da plataforma.",
        )
    return user_id

async def get_current_platform_admin(request: Request) -> uuid.UUID:
    user_id = getattr(request.state, "user_id", None)
    is_platform = getattr(request.state, "is_platform_admin", False)
    if not user_id or not is_platform:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a administradores da plataforma.",
        )
    return user_id