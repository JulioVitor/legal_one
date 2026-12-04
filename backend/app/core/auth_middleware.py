# backend/app/core/auth_middleware.py
"""
Middleware que extrai o access token do header Authorization,
decodifica o JWT e seta o ContextVar do tenant.

Não bloqueia requests sem token — rotas protegidas usam `get_current_user`
(que valida e devolve 401). O middleware só prepara o contexto.
"""
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import jwt

from app.core.security import decode_access_token
from app.core.tenant_context import reset_current_org, set_current_org


class TenantContextMiddleware(BaseHTTPMiddleware):
   async def dispatch(self, request: Request, call_next):
    auth_header = request.headers.get("Authorization", "")
    token: str | None = None
    if auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()

    token_ctx = None
    try:
        if token:
            try:
                payload = decode_access_token(token)
                if payload.get("scope") == "platform":
                    # Platform admin: não seta org
                    request.state.user_id = uuid.UUID(payload["sub"])
                    request.state.is_platform_admin = True
                else:
                    token_ctx = set_current_org(uuid.UUID(payload["org"]))
                    request.state.user_id = uuid.UUID(payload["sub"])
                    request.state.membership_id = uuid.UUID(payload["mid"])
                    request.state.organization_id = uuid.UUID(payload["org"])
            except (jwt.InvalidTokenError, ValueError):
                pass
        response: Response = await call_next(request)
        return response
    finally:
        if token_ctx is not None:
            reset_current_org(token_ctx)
            
# auth_middleware.py
async def dispatch(self, request: Request, call_next):
    auth_header = request.headers.get("Authorization", "")
    token: str | None = None
    if auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()

    token_ctx = None
    try:
        if token:
            try:
                payload = decode_access_token(token)
                print(f"[AUTH] payload={payload}")
                if payload.get("scope") == "platform":
                    print(f"[AUTH] platform admin detectado")
                    request.state.user_id = uuid.UUID(payload["sub"])
                    request.state.is_platform_admin = True
                else:
                    token_ctx = set_current_org(uuid.UUID(payload["org"]))
                    request.state.user_id = uuid.UUID(payload["sub"])
                    request.state.membership_id = uuid.UUID(payload["mid"])
                    request.state.organization_id = uuid.UUID(payload["org"])
            except (jwt.InvalidTokenError, ValueError):
                pass
        response: Response = await call_next(request)
        return response
    finally:
        if token_ctx is not None:
            reset_current_org(token_ctx)