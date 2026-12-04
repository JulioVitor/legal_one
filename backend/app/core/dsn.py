"""Montagem segura de DSN (stdlib apenas, para ser testável isoladamente)."""
from urllib.parse import quote


def build_postgres_dsn(
    *,
    host: str,
    port: int,
    db: str,
    user: str,
    password: str,
    driver: str = "postgresql",
) -> str:
    """Monta a URL de conexão escapando usuário, senha e banco.

    Senhas com caracteres como ``@ : / # ?`` não quebram a URL.
    """
    return (
        f"{driver}://{quote(user, safe='')}:{quote(password, safe='')}"
        f"@{host}:{port}/{quote(db, safe='')}"
    )
