from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core import health_checks as hc
from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def liveness() -> dict:
    """Liveness: o processo está de pé (não consulta dependências)."""
    return {"status": "ok"}


@router.get("/health/ready")
def readiness() -> JSONResponse:
    """Readiness: dependências acessíveis. Resposta sem detalhes sensíveis."""
    s = get_settings()
    results = [
        hc.run_check("postgres", lambda: hc.check_postgres(s.postgres_dsn)),
        hc.run_check(
            "redis",
            lambda: hc.check_redis(
                s.redis_host, s.redis_port, s.redis_password.get_secret_value()
            ),
        ),
    ]
    status_code, body = hc.aggregate(results)
    return JSONResponse(status_code=status_code, content=body)
