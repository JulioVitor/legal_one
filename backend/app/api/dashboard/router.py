from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth_dependencies import CurrentUser, get_current_user
from app.core.database import get_db
from app.models.client import Client
from app.models.interaction import Interaction
from app.models.legal_case import LegalCase

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
async def dashboard_summary(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Retorna contadores e listas recentes para o dashboard."""
    org_id = current.organization_id

    total_clients = (
        await db.execute(
            select(func.count(Client.id)).where(
                Client.organization_id == org_id,
                Client.status == "active",
            )
        )
    ).scalar_one()

    total_cases = (
        await db.execute(
            select(func.count(LegalCase.id)).where(
                LegalCase.organization_id == org_id,
            )
        )
    ).scalar_one()

    active_cases = (
        await db.execute(
            select(func.count(LegalCase.id)).where(
                LegalCase.organization_id == org_id,
                LegalCase.status == "active",
            )
        )
    ).scalar_one()

    total_interactions = (
        await db.execute(
            select(func.count(Interaction.id)).where(
                Interaction.organization_id == org_id,
            )
        )
    ).scalar_one()

    # Últimos 5 processos
    recent_cases = (
        await db.execute(
            select(LegalCase)
            .where(LegalCase.organization_id == org_id)
            .order_by(LegalCase.created_at.desc())
            .limit(5)
        )
    ).scalars().all()

    return {
        "counts": {
            "clients": total_clients,
            "cases": total_cases,
            "active_cases": active_cases,
            "interactions": total_interactions,
        },
        "recent_cases": [
            {
                "id": str(c.id),
                "number": c.number,
                "title": c.title,
                "status": c.status,
                "created_at": c.created_at.isoformat(),
            }
            for c in recent_cases
        ],
    }