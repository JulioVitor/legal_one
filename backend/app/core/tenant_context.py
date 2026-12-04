# backend/app/core/tenant_context.py
"""
ContextVar para o tenant (organização) da request atual.

O middleware de auth (Etapa 2.3) vai setar isso a partir do JWT.
A dependency temporária `set_tenant_from_header` seta a partir do header
`X-Org-Id` (só em desenvolvimento).
O hook `after_begin` no database.py lê e executa `SET LOCAL app.current_org`.
"""
import contextvars
import uuid

_current_org: contextvars.ContextVar[uuid.UUID | None] = contextvars.ContextVar(
    "current_org", default=None
)


def set_current_org(org_id: uuid.UUID | None) -> contextvars.Token:
    return _current_org.set(org_id)


def get_current_org() -> uuid.UUID | None:
    return _current_org.get()


def reset_current_org(token: contextvars.Token) -> None:
    _current_org.reset(token)