# backend/scripts/seed_clients.py
"""
Seed de clientes e processos de exemplo para a org 'demo'.
Idempotente.

Uso:
    docker compose exec -e PYTHONPATH=/app backend python scripts/seed_clients.py
"""
import asyncio
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.core.crypto import encrypt_document, hash_document
from app.core.tenant_context import reset_current_org, set_current_org
from app.models.client import Client
from app.models.legal_case import LegalCase
from app.models.organization import Organization
from app.models.user import User


async def main() -> None:
    settings = get_settings()
    dsn = settings.postgres_migration_dsn.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(dsn)

    async with engine.begin() as conn:
        session = AsyncSession(bind=conn, expire_on_commit=False)
        try:
            org = (
                await session.execute(
                    select(Organization).where(Organization.slug == "demo")
                )
            ).scalar_one_or_none()
            if not org:
                print("❌ Org 'demo' não encontrada. Rode seed_dev.py primeiro.")
                return

            admin = (
                await session.execute(
                    select(User).where(User.email == "admin@legalone.com.br")
                )
            ).scalar_one_or_none()
            if not admin:
                print("❌ Admin não encontrado. Rode seed_dev.py primeiro.")
                return

            token = set_current_org(org.id)

            # Cliente PF
            pf_hash = hash_document("12345678901")
            pf = (
                await session.execute(
                    select(Client).where(
                        Client.organization_id == org.id,
                        Client.document_hash == pf_hash,
                    )
                )
            ).scalar_one_or_none()
            if not pf:
                pf = Client(
                    organization_id=org.id,
                    type="PF",
                    name="João da Silva",
                    document_encrypted=encrypt_document("12345678901"),
                    document_hash=pf_hash,
                    email="joao@example.com",
                    phone="11999999999",
                    address={
                        "street": "Rua das Flores",
                        "number": "123",
                        "complement": "Apto 45",
                        "neighborhood": "Centro",
                        "city": "São Paulo",
                        "state": "SP",
                        "zip_code": "01000-000",
                    },
                    status="active",
                )
                session.add(pf)
                await session.flush()
                print(f"✅ Cliente PF criado: {pf.name}")
            else:
                print(f"ℹ️  Cliente PF já existe: {pf.name}")

            # Cliente PJ
            pj_hash = hash_document("12345678000199")
            pj = (
                await session.execute(
                    select(Client).where(
                        Client.organization_id == org.id,
                        Client.document_hash == pj_hash,
                    )
                )
            ).scalar_one_or_none()
            if not pj:
                pj = Client(
                    organization_id=org.id,
                    type="PJ",
                    name="Empresa XYZ Ltda",
                    trade_name="XYZ",
                    document_encrypted=encrypt_document("12345678000199"),
                    document_hash=pj_hash,
                    email="contato@xyz.com",
                    phone="1133334444",
                    address={
                        "street": "Av. Paulista",
                        "number": "1000",
                        "complement": "Sala 500",
                        "neighborhood": "Bela Vista",
                        "city": "São Paulo",
                        "state": "SP",
                        "zip_code": "01310-100",
                    },
                    status="active",
                )
                session.add(pj)
                await session.flush()
                print(f"✅ Cliente PJ criado: {pj.name}")
            else:
                print(f"ℹ️  Cliente PJ já existe: {pj.name}")

            # Processo (vinculado ao cliente PF)
            case = (
                await session.execute(
                    select(LegalCase).where(
                        LegalCase.organization_id == org.id,
                        LegalCase.number == "0000000-00.2026.8.26.0100",
                    )
                )
            ).scalar_one_or_none()
            if not case:
                case = LegalCase(
                    organization_id=org.id,
                    client_id=pf.id,
                    number="0000000-00.2026.8.26.0100",
                    title="Ação de indenização por danos morais",
                    court="TJSP",
                    status="active",
                    value=Decimal("50000.00"),
                    started_at=date(2026, 1, 15),
                    description="Cliente alega danos morais por negativação indevida.",
                )
                session.add(case)
                await session.flush()
                print(f"✅ Processo criado: {case.title}")
            else:
                print(f"ℹ️  Processo já existe: {case.number}")

            await session.commit()
            print("\n🎉 Seed de clientes e processos concluído.")
            reset_current_org(token)
        finally:
            await session.close()

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())