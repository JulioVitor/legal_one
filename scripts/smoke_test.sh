#!/usr/bin/env bash
# Verificação ponta a ponta da Etapa 2.0. Rode DEPOIS de `make up`.
set -uo pipefail
cd "$(dirname "$0")/.."

PORT="$(grep -E '^NGINX_HOST_PORT=' .env 2>/dev/null | cut -d= -f2)"
PORT="${PORT:-8080}"
BASE="http://127.0.0.1:${PORT}"
FAILS=0

pass() { echo "  [OK]   $1"; }
fail() { echo "  [FALHA] $1"; FAILS=$((FAILS + 1)); }
# `docker compose port` devolve vazio ou ":0" quando a porta NÃO está publicada.
is_published() { [[ "$1" =~ :[1-9][0-9]*$ ]]; }

echo "Aguardando a API ficar pronta (até 180s; o frontend instala dependências na primeira vez)..."
for _ in $(seq 1 90); do
  if curl -fsS "${BASE}/api/health/ready" >/dev/null 2>&1; then break; fi
  sleep 2
done

echo "Verificações:"
body="$(curl -fsS "${BASE}/api/health" 2>/dev/null || true)"
[[ "$body" == *'"ok"'* ]] && pass "GET /api/health responde ok" || fail "GET /api/health"

ready="$(curl -sS "${BASE}/api/health/ready" 2>/dev/null || true)"
[[ "$ready" == *'"postgres":"up"'* && "$ready" == *'"redis":"up"'* ]] \
  && pass "GET /api/health/ready: postgres e redis ativos" || fail "GET /api/health/ready ($ready)"

code="$(curl -s -o /dev/null -w '%{http_code}' "${BASE}/" || true)"
[ "$code" = "200" ] && pass "GET / (frontend via Nginx) = 200" || fail "GET / retornou $code"

code="$(curl -s -o /dev/null -w '%{http_code}' "${BASE}/api/docs" || true)"
[ "$code" = "200" ] && pass "GET /api/docs (Swagger em desenvolvimento) = 200" || fail "GET /api/docs retornou $code"

headers="$(curl -sI "${BASE}/" || true)"
echo "$headers" | grep -qi '^x-content-type-options: nosniff' && pass "cabeçalho X-Content-Type-Options presente" || fail "cabeçalho X-Content-Type-Options ausente"
echo "$headers" | grep -qi '^server: nginx/' && fail "versão do Nginx exposta" || pass "versão do Nginx não exposta"

pg="$(docker compose port postgres 5432 2>/dev/null || true)"
[[ "$pg" == 127.0.0.1:* ]] && pass "PostgreSQL publicado somente em 127.0.0.1 ($pg)" || fail "PostgreSQL com publicação inesperada ('$pg')"

rd="$(docker compose port redis 6379 2>/dev/null || true)"
is_published "$rd" && fail "Redis publicado no host ($rd)" || pass "Redis não publicado no host"

bk="$(docker compose port backend 8000 2>/dev/null || true)"
is_published "$bk" && fail "Backend publicado ($bk)" || pass "Backend não publicado direto (somente via Nginx)"

echo
if [ "$FAILS" -eq 0 ]; then echo "Resultado: TODAS as verificações passaram."; exit 0; fi
echo "Resultado: $FAILS verificação(ões) falharam."; exit 1
