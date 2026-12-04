# backend/scripts/seed_roles.py
"""
Seed de papéis fixos (globais, organization_id=NULL) e permissões.
Idempotente: pode rodar várias vezes sem duplicar.

Uso:
    docker compose exec -e PYTHONPATH=/app backend python scripts/seed_roles.py
"""
import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.models.role import Permission, Role, RolePermission


# Catálogo de permissões (recurso:ação)
PERMISSIONS = [
    # Clientes
    ("clients:read", "Ler clientes"),
    ("clients:write", "Criar/editar clientes"),
    ("clients:delete", "Excluir clientes"),
    # Processos
    ("cases:read", "Ler processos"),
    ("cases:write", "Criar/editar processos"),
    ("cases:delete", "Excluir processos"),
    # Tarefas
    ("tasks:read", "Ler tarefas"),
    ("tasks:write", "Criar/editar tarefas"),
    ("tasks:delete", "Excluir tarefas"),
    ("tasks:update_status", "Alterar status de tarefa (com observação)"),
    # Documentos
    ("documents:read", "Ler documentos"),
    ("documents:write", "Criar/editar documentos"),
    ("documents:delete", "Excluir documentos"),
    # Financeiro
    ("finance:read", "Ler financeiro"),
    ("finance:write", "Criar/editar lançamentos"),
    ("finance:reverse", "Estornar pagamentos"),
    # Cobranças
    ("collections:read", "Ler cobranças"),
    ("collections:write", "Criar/editar cobranças"),
    # Administração
    ("users:manage", "Gerenciar usuários da organização"),
    ("settings:manage", "Gerenciar configurações da organização"),
    ("billing:request", "Solicitar contratação de plano"),
    # Relatórios
    ("reports:read", "Ler relatórios"),
]

# Matriz papel × permissões (papéis globais)
ROLES_MATRIX = {
    "Administrador": [
        "clients:read", "clients:write", "clients:delete",
        "cases:read", "cases:write", "cases:delete",
        "tasks:read", "tasks:write", "tasks:delete", "tasks:update_status",
        "documents:read", "documents:write", "documents:delete",
        "finance:read", "finance:write", "finance:reverse",
        "collections:read", "collections:write",
        "users:manage", "settings:manage", "billing:request",
        "reports:read",
    ],
    "Advogado": [
        "clients:read", "clients:write",
        "cases:read", "cases:write", "cases:delete",
        "tasks:read", "tasks:write", "tasks:delete", "tasks:update_status",
        "documents:read", "documents:write", "documents:delete",
        "finance:read",
        "collections:read",
        "reports:read",
    ],
    "Colaborador": [
        "clients:read",
        "cases:read",
        "tasks:read", "tasks:update_status",
        "documents:read", "documents:write",
    ],
    "Financeiro": [
        "clients:read",
        "cases:read",
        "tasks:read",
        "documents:read",
        "finance:read", "finance:write", "finance:reverse",
        "collections:read", "collections:write",
        "reports:read",
    ],
}


async def main() -> None:
    settings = get_settings()
    dsn = settings.postgres_migration_dsn.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(dsn)

    async with engine.begin() as conn:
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
            print(f"✅ Permissões garantidas: {len(PERMISSIONS)}")

            # Mapa code → id
            perm_by_code = {
                p.code: p.id
                for p in (
                    await session.execute(select(Permission))
                ).scalars().all()
            }

            # 2) Papéis globais + RolePermissions
            for role_name, perm_codes in ROLES_MATRIX.items():
                role = (
                    await session.execute(
                        select(Role).where(
                            Role.organization_id.is_(None),
                            Role.name == role_name,
                        )
                    )
                ).scalar_one_or_none()

                if role is None:
                    role = Role(
                        organization_id=None,
                        name=role_name,
                        description=f"Papel de sistema: {role_name}",
                    )
                    session.add(role)
                    await session.flush()
                    print(f"✅ Papel criado: {role_name}")
                else:
                    print(f"ℹ️  Papel já existe: {role_name}")

                # Sincroniza permissões (idempotente: só adiciona as que faltam)
                current = set(
                    (
                        await session.execute(
                            select(RolePermission.permission_id).where(
                                RolePermission.role_id == role.id
                            )
                        )
                    ).scalars().all()
                )
                for code in perm_codes:
                    perm_id = perm_by_code[code]
                    if perm_id not in current:
                        session.add(
                            RolePermission(role_id=role.id, permission_id=perm_id)
                        )

            await session.commit()
            print("\n🎉 Seed de papéis concluído.")

        finally:
            await session.close()

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())