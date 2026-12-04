"""Verificações de saúde dos componentes.

Regras de segurança:
- o corpo da resposta nunca inclui mensagens de exceção, hosts ou credenciais;
- o log registra apenas o nome do componente e a CLASSE da exceção.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable, Sequence

logger = logging.getLogger("legalone.health")


@dataclass(frozen=True)
class ComponentResult:
    name: str
    ok: bool


def run_check(name: str, check: Callable[[], None]) -> ComponentResult:
    try:
        check()
    except Exception as exc:  # noqa: BLE001 - qualquer falha significa "down"
        logger.warning("health check falhou: %s (%s)", name, type(exc).__name__)
        return ComponentResult(name, False)
    return ComponentResult(name, True)


def aggregate(results: Sequence[ComponentResult]) -> tuple[int, dict]:
    all_ok = all(r.ok for r in results)
    body = {
        "status": "ok" if all_ok else "unavailable",
        "components": {r.name: ("up" if r.ok else "down") for r in results},
    }
    return (200 if all_ok else 503), body


def check_postgres(dsn: str, timeout: int = 3) -> None:
    import psycopg

    with psycopg.connect(dsn, connect_timeout=timeout) as conn:
        conn.execute("SELECT 1")


def check_redis(host: str, port: int, password: str, timeout: int = 3) -> None:
    import redis

    client = redis.Redis(
        host=host,
        port=port,
        password=password,
        socket_timeout=timeout,
        socket_connect_timeout=timeout,
    )
    try:
        if not client.ping():
            raise RuntimeError("ping sem resposta")
    finally:
        client.close()
