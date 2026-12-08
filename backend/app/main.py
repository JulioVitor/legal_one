# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth.router import router as auth_router
from app.api.billing.router import router as billing_router
from app.api.invitations.router import router as invitations_router
from app.api.professional_registrations.router import router as prof_reg_router
from app.api.roles.router import router as roles_router
from app.api.users.router import router as users_router
from app.core.auth_middleware import TenantContextMiddleware
from app.core.config import get_settings
from app.core.health_router import router as health_router
from app.core.plan_guard import PlanGuardMiddleware
from app.api.platform.router import router as platform_router
from app.api.clients.router import router as clients_router
from app.api.cases.router import router as cases_router
from app.api.dashboard.router import router as dashboard_router

def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="LegalOne API",
        version="0.1.0",
        docs_url=None if settings.is_production else "/api/docs",
        openapi_url=None if settings.is_production else "/api/openapi.json",
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://localhost:8080"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Ordem: TenantContext (set org) → PlanGuard (usa org)
    app.add_middleware(PlanGuardMiddleware)
    app.add_middleware(TenantContextMiddleware)
    app.include_router(dashboard_router, prefix="/api")
    app.include_router(health_router, prefix="/api")
    app.include_router(auth_router, prefix="/api")
    app.include_router(roles_router, prefix="/api")
    app.include_router(users_router, prefix="/api")
    app.include_router(invitations_router, prefix="/api")
    app.include_router(prof_reg_router, prefix="/api")
    app.include_router(billing_router, prefix="/api")
    app.include_router(platform_router, prefix="/api")
    app.include_router(clients_router, prefix="/api")
    app.include_router(cases_router, prefix="/api")

    
    return app


app = create_app()