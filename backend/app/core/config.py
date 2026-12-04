from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.dsn import build_postgres_dsn


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    app_env: Literal["development", "production", "test"] = "development"

    # Postgres admin (Alembic)
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr

    # Postgres app (RLS)
    postgres_app_user: str = "legalone_app"
    postgres_app_password: SecretStr

    # Redis
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: SecretStr

    # JWT / Sessão
    secret_key: SecretStr
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def postgres_dsn(self) -> str:
        return build_postgres_dsn(
            host=self.postgres_host,
            port=self.postgres_port,
            db=self.postgres_db,
            user=self.postgres_app_user,
            password=self.postgres_app_password.get_secret_value(),
        )

    @property
    def postgres_migration_dsn(self) -> str:
        return build_postgres_dsn(
            host=self.postgres_host,
            port=self.postgres_port,
            db=self.postgres_db,
            user=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
        )
    """Configuração via variáveis de ambiente. Segredos não têm valor padrão:
    se faltarem, a aplicação não sobe (falha rápida)."""

    model_config = SettingsConfigDict(extra="ignore")

    app_env: Literal["development", "production", "test"] = "development"

    # Postgres: conexão "admin" (superuser, usada pelo Alembic)
    postgres_host: str = "postgres"
    postgres_port: int = 5432
    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr

    # Postgres: conexão da aplicação (role com RLS, sem BYPASSRLS)
    postgres_app_user: str = "legalone_app"
    postgres_app_password: SecretStr

    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: SecretStr

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def postgres_dsn(self) -> str:
        """DSN da aplicação (role legalone_app, sujeito a RLS)."""
        return build_postgres_dsn(
            host=self.postgres_host,
            port=self.postgres_port,
            db=self.postgres_db,
            user=self.postgres_app_user,
            password=self.postgres_app_password.get_secret_value(),
        )

    @property
    def postgres_migration_dsn(self) -> str:
        """DSN das migrations (role legalone, superuser)."""
        return build_postgres_dsn(
            host=self.postgres_host,
            port=self.postgres_port,
            db=self.postgres_db,
            user=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]