# backend/app/core/security.py
"""
Segurança: hash de senha (Argon2id) e JWT (access token).
Refresh token é gerenciado separadamente (modelo + serviço).
"""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings

# Instância global do hasher (Argon2id com parâmetros default do argon2-cffi)
_password_hasher = PasswordHasher()

# Algoritmo do JWT
JWT_ALGORITHM = "HS256"


def hash_password(plain: str) -> str:
    """Gera hash Argon2id da senha."""
    return _password_hasher.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Verifica senha contra hash Argon2id. Retorna False se não bater."""
    try:
        _password_hasher.verify(hashed, plain)
        return True
    except (VerifyMismatchError, InvalidHashError):
        return False


def needs_rehash(hashed: str) -> bool:
    """Verifica se o hash usa parâmetros antigos e precisa ser regerado."""
    return _password_hasher.check_needs_rehash(hashed)


def create_access_token(
    *,
    user_id: uuid.UUID,
    organization_id: uuid.UUID,
    membership_id: uuid.UUID,
    expires_delta: timedelta | None = None,
) -> str:
    """Cria access token JWT com claims sub, org, mid."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_ttl_minutes))

    payload = {
        "sub": str(user_id),
        "org": str(organization_id),
        "mid": str(membership_id),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """
    Decodifica e valida o access token.
    Lança jwt.InvalidTokenError (ou subclasse) se inválido/expirado.
    """
    settings = get_settings()
    payload = jwt.decode(
        token,
        settings.secret_key.get_secret_value(),
        algorithms=[JWT_ALGORITHM],
        options={"require": ["sub",  "exp", "iat", "type"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Token não é do tipo access.")
    return payload


# ============================================================
# Refresh token: gerado como string aleatória, armazenado como hash SHA-256
# ============================================================

def generate_refresh_token() -> str:
    """Gera um refresh token opaco (URL-safe, ~64 chars)."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    """Hash SHA-256 do refresh token (nunca guardar em claro)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def create_access_token_platform(*, user_id: uuid.UUID, expires_delta: timedelta | None = None) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_ttl_minutes))

    payload = {
        "sub": str(user_id),
        "scope": "platform",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, settings.secret_key.get_secret_value(), algorithm=JWT_ALGORITHM)