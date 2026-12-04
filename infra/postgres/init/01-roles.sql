-- infra/postgres/init/01-roles.sql
-- Executa apenas na primeira inicialização do volume do Postgres.
-- Cria os roles da aplicação e do Alembic, com RLS habilitada por padrão.

-- Role da aplicação: sem BYPASSRLS (a RLS será aplicada de verdade)
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'legalone_app') THEN
        CREATE ROLE legalone_app
            LOGIN
            PASSWORD 'CHANGE_ME_APP_PASSWORD'
            NOSUPERUSER
            NOBYPASSRLS
            NOCREATEDB
            NOCREATEROLE
            INHERIT;
    END IF;
END
$$;

-- Permissões no banco legalone
GRANT CONNECT ON DATABASE legalone TO legalone_app;
GRANT USAGE ON SCHEMA public TO legalone_app;
GRANT CREATE ON SCHEMA public TO legalone_app;

-- Permissões nas tabelas existentes (para futuras migrations)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO legalone_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO legalone_app;

-- Permissões padrão para tabelas futuras (criadas pelas migrations)
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO legalone_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO legalone_app;

-- ⚠️ NÃO damos BYPASSRLS ao legalone_app. Ele respeita a RLS.
-- ⚠️ O role `legalone` (superuser) continua sendo o dono das tabelas e das migrations.