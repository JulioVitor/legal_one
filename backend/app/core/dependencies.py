# backend/app/core/dependencies.py
"""
Dependencies temporárias para a Etapa 2.2.
Na Etapa 2.3, o middleware de auth vai substituir isso.
"""
import uuid

from fastapi import Header, HTTPException

from app.core.tenant_context import reset_current_org, set_current_org


async def set_tenant_from_header(
    x_org_id: str | None = Header(default=None, alias="X-Org-Id"),
) -> None:
    """
    Dependency TEMPORÁRIA (dev only).
    Lê o header X-Org-Id, valida como UUID e seta no ContextVar.

    Na Etapa 2.3, será substituída por middleware que extrai `org` do JWT.
    """
    if x_org_id is None:
        raise HTTPException(
            status_code=400,
            detail="Header X-Org-Id é obrigatório (temporário, até a Etapa 2.3).",
        )
    try:
        org_id = uuid.UUID(x_org_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="X-Org-Id inválido (não é UUID).")

    token = set_current_org(org_id)
    try:
        yield
    finally:
        reset_current_org(token)