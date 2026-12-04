# backend/app/core/access_mode.py
"""
ContextVar para o modo de acesso calculado a cada requisição.

Modos: 'full', 'read_only', 'suspended'.
Setado pelo PlanGuardMiddleware a partir do estado da assinatura e da organização.
"""
import contextvars

_access_mode: contextvars.ContextVar[str] = contextvars.ContextVar(
    "access_mode", default="full"
)
_access_warnings: contextvars.ContextVar[list[str]] = contextvars.ContextVar(
    "access_warnings", default=[]
)
_billing_context: contextvars.ContextVar[dict] = contextvars.ContextVar(
    "billing_context", default={}
)


def set_access_mode(mode: str, warnings: list[str] | None = None, ctx: dict | None = None) -> None:
    _access_mode.set(mode)
    _access_warnings.set(warnings or [])
    _billing_context.set(ctx or {})


def get_access_mode() -> str:
    return _access_mode.get()


def get_access_warnings() -> list[str]:
    return _access_warnings.get()


def get_billing_context() -> dict:
    return _billing_context.get()