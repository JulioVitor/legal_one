"""Testes dos endpoints (requerem fastapi/httpx: rodam no container via `make test`)."""
from fastapi.testclient import TestClient

from app.core import health_checks as hc
from app.main import app

client = TestClient(app)


def test_liveness_responde_ok():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_readiness_com_dependencias_ok(monkeypatch):
    monkeypatch.setattr(hc, "check_postgres", lambda *a, **k: None)
    monkeypatch.setattr(hc, "check_redis", lambda *a, **k: None)
    resp = client.get("/api/health/ready")
    assert resp.status_code == 200
    assert resp.json() == {
        "status": "ok",
        "components": {"postgres": "up", "redis": "up"},
    }


def test_readiness_com_postgres_fora_retorna_503_sem_vazar_segredos(monkeypatch):
    def falha(*a, **k):
        raise RuntimeError("senha-pg-de-teste senha-redis-de-teste")

    monkeypatch.setattr(hc, "check_postgres", falha)
    monkeypatch.setattr(hc, "check_redis", lambda *a, **k: None)
    resp = client.get("/api/health/ready")
    assert resp.status_code == 503
    assert resp.json()["components"] == {"postgres": "down", "redis": "up"}
    assert "senha-pg-de-teste" not in resp.text
    assert "senha-redis-de-teste" not in resp.text
