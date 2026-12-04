# backend/scripts/seed_dev.py
"""
Seed de desenvolvimento: cria organização, usuário admin, role e membership.
Idempotente: pode ser rodado várias vezes sem duplicar.

Uso:
    docker compose exec -e PYTHONPATH=/app backend python scripts/seed_dev.py
"""
import asyncio
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.role import Permission, Role
from app.models.user import User

ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "admin@legalone.local")
ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "admin12345")
ORG_NAME = os.getenv("SEED_ORG_NAME", "Escritório Demo")
ORG_SLUG = os.getenv("SEED_ORG_SLUG", "demo")
ORG_DOCUMENT = os.getenv("SEED_ORG_DOCUMENT", "00000000000191")

# Permissões básicas (V1)
PERMISSIONS = [
    ("clients:read", "Ler clientes"),
    ("clients:write", "Criar/editar clientes"),
    ("clients:delete", "Excluir clientes"),
    ("cases:read", "Ler processos"),
    ("cases:write", "Criar/editar processos"),
    ("cases:delete", "Excluir processos"),
    ("tasks:read", "Ler tarefas"),
    ("tasks:write", "Criar/editar tarefas"),
    ("tasks:delete", "Excluir tarefas"),
    ("documents:read", "Ler documentos"),
    ("documents:write", "Criar/editar documentos"),
    ("documents:delete", "Excluir documentos"),
    ("finance:read", "Ler financeiro"),
    ("finance:write", "Criar/editar lançamentos"),
    ("finance:reverse", "Estornar pagamentos"),
    ("billing:request", "Solicitar contratação de plano"),
    ("users:manage", "Gerenciar usuários da organização"),
    ("settings:manage", "Gerenciar configurações da organização"),
]


async def main() -> None:
    settings = get_settings()
    dsn = settings.postgres_migration_dsn.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(dsn)

    async with engine.begin() as conn:
        from sqlalchemy.ext.asyncio import AsyncSession

        session = AsyncSession(bind=conn, expire_on_commit=False)

        try:
            # 1) Permissões
            for code, desc in PERMISSIONS:
                exists = (
                    await session.execute(
                        select(Permission).where(Permission.code == code)
                    )
                ).scalar_one_or_none()
                if not exists:
                    session.add(Permission(code=code, description=desc))
            await session.flush()

            # 2) Organização
            org = (
                await session.execute(
                    select(Organization).where(Organization.slug == ORG_SLUG)
                )
            ).scalar_one_or_none()
            if not org:
                org = Organization(
                    name=ORG_NAME,
                    slug=ORG_SLUG,
                    document=ORG_DOCUMENT,
                    status="active",
                    timezone="America/Sao_Paulo",
                )
                session.add(org)
                await session.flush()
                print(f"✅ Organização criada: {org.name} ({org.slug})")
            else:
                print(f"ℹ️  Organização já existe: {org.name}")

            # 3) Usuário admin
            user = (
                await session.execute(select(User).where(User.email == ADMIN_EMAIL))
            ).scalar_one_or_none()
            if not user:
                user = User(
                    email=ADMIN_EMAIL,
                    name="Administrador Demo",
                    password_hash=hash_password(ADMIN_PASSWORD),
                    is_active=True,
                )
                session.add(user)
                await session.flush()
                print(f"✅ Usuário criado: {user.email} (senha: {ADMIN_PASSWORD})")
            else:
                print(f"ℹ️  Usuário já existe: {user.email}")

            # 4) Role "Administrador" para a org
            role = (
                await session.execute(
                    select(Role).where(
                        Role.organization_id.is_(None),
                        Role.name == "Administrador",
                    )
                )
            ).scalar_one_or_none()
            if not role:
                raise RuntimeError("Papel global 'Administrador' não existe. Rode seed_roles.py primeiro.")    

            # 5) Membership
            membership = (
                await session.execute(
                    select(Membership).where(
                        Membership.user_id == user.id,
                        Membership.organization_id == org.id,
                    )
                )
            ).scalar_one_or_none()
            if not membership:
                membership = Membership(
                    organization_id=org.id,
                    user_id=user.id,
                    role_id=role.id,
                    status="active",
                )
                session.add(membership)
                await session.flush()
                print("✅ Membership criada")

            await session.commit()
            print("\n🎉 Seed concluído com sucesso!")
            print(f"   Login: {ADMIN_EMAIL} / {ADMIN_PASSWORD}")
            print(f"   Org:   {ORG_SLUG} ({org.id})")

        finally:
            await session.close()

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())