# backend/scripts/seed_plans.py
"""
Seed dos planos (Solo, Escritório, Professional) e assinatura trialing
para organizações existentes.
Idempotente.

Uso:
    docker compose exec -e PYTHONPATH=/app backend python scripts/seed_plans.py
"""
import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.models.organization import Organization
from app.models.plan import Plan
from app.models.subscription import Subscription


PLANS = [
    {
        "code": "solo",
        "name": "Solo",
        "description": "Para advogados autônomos",
        "price_brl": Decimal("49.00"),
        "trial_days": 15,
        "limits": {"max_users": 1, "storage_bytes": 2 * 1024**3},  # 2 GB
        "features": [],  # Solo: só dashboard básico
    },
    {
        "code": "office",
        "name": "Escritório",
        "description": "Para pequenos escritórios",
        "price_brl": Decimal("99.00"),
        "trial_days": 15,
        "limits": {"max_users": 5, "storage_bytes": 10 * 1024**3},  # 10 GB
        "features": ["dashboard_full", "reports", "csv_export", "activity_history", "team_management"],
    },
    {
        "code": "professional",
        "name": "Professional",
        "description": "Para escritórios maiores",
        "price_brl": Decimal("179.00"),
        "trial_days": 15,
        "limits": {"max_users": 15, "storage_bytes": 50 * 1024**3},  # 50 GB
        "features": ["dashboard_full", "reports", "csv_export", "activity_history", "team_management"],
    },
]


async def main() -> None:
    settings = get_settings()
    dsn = settings.postgres_migration_dsn.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(dsn)

    async with engine.begin() as conn:
        session = AsyncSession(bind=conn, expire_on_commit=False)
        try:
            # 1) Planos
            plans_by_code: dict[str, Plan] = {}
            for data in PLANS:
                plan = (
                    await session.execute(
                        select(Plan).where(Plan.code == data["code"])
                    )
                ).scalar_one_or_none()
                if not plan:
                    plan = Plan(**data, is_active=True)
                    session.add(plan)
                    await session.flush()
                    print(f"✅ Plano criado: {plan.name}")
                else:
                    print(f"ℹ️  Plano já existe: {plan.name}")
                plans_by_code[plan.code] = plan

            # 2) Assinatura trialing para orgs sem assinatura
            orgs = (await session.execute(select(Organization))).scalars().all()
            now = datetime.now(timezone.utc)
            default_plan = plans_by_code["office"]

            for org in orgs:
                sub = (
                    await session.execute(
                        select(Subscription).where(
                            Subscription.organization_id == org.id
                        )
                    )
                ).scalar_one_or_none()
                if sub:
                    print(f"ℹ️  Org '{org.slug}' já tem assinatura ({sub.status})")
                    continue

                sub = Subscription(
                    organization_id=org.id,
                    plan_id=default_plan.id,
                    status="trialing",
                    started_at=now,
                    trial_ends_at=now + timedelta(days=default_plan.trial_days),
                )
                session.add(sub)
                print(
                    f"✅ Assinatura trialing criada para '{org.slug}' "
                    f"(plano {default_plan.name}, trial até {sub.trial_ends_at:%d/%m/%Y})"
                )

            await session.commit()
            print("\n🎉 Seed de planos concluído.")
        finally:
            await session.close()

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())