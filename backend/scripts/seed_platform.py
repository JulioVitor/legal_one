# scripts/seed_platform.py
import asyncio, os
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.user import User

async def main():
    settings = get_settings()
    dsn = settings.postgres_migration_dsn.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(dsn)
    async with engine.begin() as conn:
        session = AsyncSession(bind=conn, expire_on_commit=False)
        try:
            email = "platform@legalone.com.br"
            user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
            if user:
                print(f"ℹ️  Admin de plataforma já existe: {email}")
            else:
                user = User(
                    email=email,
                    name="Admin ByteSolutions",
                    password_hash=hash_password("admin12345"),
                    is_active=True,
                    is_platform_admin=True,
                )
                session.add(user)
                await session.commit()
                print(f"✅ Admin de plataforma criado: {email} / admin12345")
        finally:
            await session.close()
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(main())