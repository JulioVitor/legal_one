# backend/app/services/auth.py
"""
Serviço de autenticação: login, refresh (com rotação e detecção de reuso), logout.
"""
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    needs_rehash,
    verify_password,
)
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.core.security import create_access_token_platform


# backend/app/services/auth.py

async def _login_lookup(
    db: AsyncSession, email: str
) -> tuple[uuid.UUID, str, str, uuid.UUID, uuid.UUID] | None:
    """
    Faz o lookup de login via função SQL SECURITY DEFINER,
    que ignora a RLS (operação de sistema).
    Retorna (user_id, name, password_hash, membership_id, organization_id) ou None.
    """
    from sqlalchemy import text

    row = (
        await db.execute(
            text(
                "SELECT user_id, user_name, password_hash, membership_id, organization_id "
                "FROM login_lookup(:email)"
            ),
            {"email": email},
        )
    ).first()
    if row is None:
        return None
    return row  # type: ignore[return-value]


# backend/app/services/auth.py (ajustar o login)

async def _platform_login_lookup(db: AsyncSession, email: str):
    """Lookup de platform admin (SECURITY DEFINER)."""
    from sqlalchemy import text
    row = (
        await db.execute(
            text("SELECT * FROM platform_login_lookup(:email)"),
            {"email": email},
        )
    ).first()
    return row


async def login(
    db: AsyncSession, email: str, password: str
) -> tuple[str, str, int]:
    settings = get_settings()

    # 1) Tenta platform admin primeiro
    platform_row = await _platform_login_lookup(db, email)
    if platform_row is not None:
        user_id, user_name, password_hash, is_platform_admin = platform_row
        if is_platform_admin and verify_password(password, password_hash):
            access_token = create_access_token_platform(user_id=user_id)
            refresh_plain = generate_refresh_token()
            refresh_row = RefreshToken(
                membership_id=None,
                user_id=user_id,
                family_id=uuid.uuid4(),
                token_hash=hash_refresh_token(refresh_plain),
                expires_at=datetime.now(timezone.utc)
                + timedelta(days=settings.refresh_token_ttl_days),
            )
            db.add(refresh_row)
            await db.commit()
            return access_token, refresh_plain, settings.access_token_ttl_minutes * 60

    # 2) Login normal (membership)
    result = await _login_lookup(db, email)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas.",
        )

    user_id, user_name, password_hash, membership_id, organization_id = result
    if not verify_password(password, password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas.",
        )

    access_token = create_access_token(
        user_id=user_id,
        organization_id=organization_id,
        membership_id=membership_id,
    )

    refresh_plain = generate_refresh_token()
    refresh_row = RefreshToken(
        membership_id=membership_id,
        user_id=None,
        family_id=uuid.uuid4(),
        token_hash=hash_refresh_token(refresh_plain),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.refresh_token_ttl_days),
    )
    db.add(refresh_row)
    await db.commit()

    return access_token, refresh_plain, settings.access_token_ttl_minutes * 60

async def refresh(
    db: AsyncSession, refresh_plain: str
) -> tuple[str, str, int]:
    """
    Rotação de refresh token com detecção de reuso.

    - Se o token for válido e não revogado: revoga o atual, emite um novo
      (mesma família), retorna novo access + refresh.
    - Se o token for válido mas já revogado (reuso): revoga TODA a família
      e retorna 401. (Indica roubo.)
    """
    settings = get_settings()
    token_hash = hash_refresh_token(refresh_plain)

    row = (
        await db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
    ).scalar_one_or_none()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido.",
        )

    now = datetime.now(timezone.utc)

    if row.revoked_at is not None:
        # REUSO DETECTADO: revoga toda a família
        await db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == row.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reutilizado. Faça login novamente.",
        )

    if row.expires_at < now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expirado.",
        )

    # Revoga o atual
    row.revoked_at = now

    # Emite novo refresh (mesma família)
    new_plain = generate_refresh_token()
    new_row = RefreshToken(
        membership_id=row.membership_id,
        family_id=row.family_id,
        token_hash=hash_refresh_token(new_plain),
        expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
    )
    db.add(new_row)
    await db.flush()
    row.replaced_by_id = new_row.id

    # Novo access token (precisa buscar membership para os claims)
    from sqlalchemy import text
    membership_row = (
        await db.execute(
            text("SELECT user_id, organization_id FROM refresh_lookup(:mid)"),
            {"mid": row.membership_id},
        )
    ).first()

    if membership_row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Membership não encontrada.",
        )

    access_token = create_access_token(
        user_id=membership_row[0],
        organization_id=membership_row[1],
        membership_id=row.membership_id,
    )

    await db.commit()

    ttl = settings.access_token_ttl_minutes * 60
    return access_token, new_plain, ttl


async def logout(db: AsyncSession, refresh_plain: str) -> None:
    """
    Revoga o refresh token informado (apenas ele, não a família).
    Idempotente: se já revogado/expirado, não faz nada.
    """
    token_hash = hash_refresh_token(refresh_plain)
    now = datetime.now(timezone.utc)
    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )
    await db.commit()