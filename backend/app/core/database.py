# backend/app/core/database.py
from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.tenant_context import get_current_org

settings = get_settings()

dsn = settings.postgres_dsn.replace("postgresql://", "postgresql+asyncpg://")

engine = create_async_engine(
    dsn,
    echo=False,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


@event.listens_for(Session, "after_begin")
def _set_tenant_on_begin(session, transaction, connection):
    """
    Hook executado no início de cada transação de Session.
    Lê o ContextVar e executa SET LOCAL app.current_org.
    """
    org_id = get_current_org()
    if org_id is not None:
        connection.exec_driver_sql(f"SET LOCAL app.current_org = '{org_id}';")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()