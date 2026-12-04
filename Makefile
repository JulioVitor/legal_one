# Usa ">" em vez de TAB nas receitas (GNU make >= 3.82, padrão no Fedora).
.RECIPEPREFIX := >
COMPOSE := docker compose
.DEFAULT_GOAL := help

.PHONY: help init config up down logs ps smoke test test-unit validate

help: ## Lista os comandos
> @grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "} {printf "  %-10s %s\n", $$1, $$2}'

init: ## Cria o .env com senhas aleatórias
> ./scripts/init-env.sh

config: ## Valida o docker-compose.yml (precisa do .env)
> $(COMPOSE) config --quiet

up: ## Constrói e sobe todos os serviços
> $(COMPOSE) up -d --build

down: ## Para os serviços (mantém os dados)
> $(COMPOSE) down

logs: ## Acompanha os logs
> $(COMPOSE) logs -f --tail=100

ps: ## Estado dos serviços
> $(COMPOSE) ps

smoke: ## Verificação ponta a ponta (após make up)
> ./scripts/smoke_test.sh

test: ## Testes do backend dentro do container
> $(COMPOSE) run --rm --no-deps backend python -m pytest -q

test-unit: ## Testes unitários sem dependências (python do host)
> cd backend && python3 -m unittest tests.test_dsn tests.test_health_checks -v

validate: ## Validação estática da Etapa 2.0 (sem Docker)
> python3 scripts/validate_stage_2_0.py
