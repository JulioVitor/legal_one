# backend/scripts/test_tenant_hook.py
"""
Teste de isolamento do hook after_begin + ContextVar + RLS.

Cria uma organização via role `legalone` (superuser, ignora RLS),
depois tenta ler via role `legalone_app` (respeita RLS) com e sem
o ContextVar setado.

Uso:
    docker compose exec backend python scripts/test_tenant_hook.py
"""
import asyncio
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import get_settings
from app.core.tenant_context import set_current_org, reset_current_org


async def main() -> None:
    settings = get_settings()

    # Engine como superuser (legalone) — ignora RLS, pode criar org
    admin_dsn = settings.postgres_migration_dsn.replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    admin_engine = create_async_engine(admin_dsn)

    # Engine como app (legalone_app) — respeita RLS
    app_dsn = settings.postgres_dsn.replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    app_engine = create_async_engine(app_dsn)

    org_id = uuid.uuid4()
    slug = f"teste-{org_id.hex[:8]}"

    try:
        # 1) Cria org via superuser
        async with admin_engine.begin() as conn:
            await conn.execute(
                text("""
                    INSERT INTO organizations (id, name, slug, status)
                    VALUES (:id, :name, :slug, 'active')
                """),
                {"id": org_id, "name": "Org de Teste", "slug": slug},
            )
        print(f"✅ Org criada: {org_id} (slug: {slug})")

        # 2) SEM current_org → deve ver 0
        async with app_engine.connect() as conn:
            result = await conn.execute(text("SELECT count(*) FROM organizations"))
            count = result.scalar()
            print(f"🔒 Sem current_org → organizations visíveis: {count} (esperado: 0)")
            assert count == 0, f"FALHOU: esperado 0, veio {count}"

        # 3) COM current_org setado via ContextVar → hook after_begin dispara SET LOCAL
        token = set_current_org(org_id)
        try:
            async with app_engine.connect() as conn:
                result = await conn.execute(
                    text("SELECT id, name FROM organizations")
                )
                rows = result.fetchall()
                print(f"🔓 Com current_org → organizations visíveis: {len(rows)}")
                for row in rows:
                    print(f"   - {row[0]} | {row[1]}")
                assert len(rows) == 1, f"FALHOU: esperado 1, veio {len(rows)}"
                assert rows[0][0] == org_id, "FALHOU: id errado"
        finally:
            reset_current_org(token)

        # 4) Limpa (via superuser)
        async with admin_engine.begin() as conn:
            await conn.execute(
                text("DELETE FROM organizations WHERE id = :id"), {"id": org_id}
            )
        print("🧹 Org de teste removida.")

        print("\n🎉 TODOS OS TESTES PASSARAM.")

    finally:
        await admin_engine.dispose()
        await app_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())