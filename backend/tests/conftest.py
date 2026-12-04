import os

# Valores fictícios apenas para os testes (nenhum serviço real é contatado).
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("POSTGRES_DB", "test_db")
os.environ.setdefault("POSTGRES_USER", "test_user")
os.environ.setdefault("POSTGRES_PASSWORD", "senha-pg-de-teste")
os.environ.setdefault("REDIS_PASSWORD", "senha-redis-de-teste")
