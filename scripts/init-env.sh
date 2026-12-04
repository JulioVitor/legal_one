#!/usr/bin/env bash
# Cria o .env a partir do .env.example com senhas aleatórias. Não sobrescreve um .env existente.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -e .env ]; then
  echo ".env já existe; nada foi alterado." >&2
  exit 1
fi
command -v openssl >/dev/null 2>&1 || { echo "openssl não encontrado (sudo dnf install openssl)." >&2; exit 1; }

umask 077
gen() { openssl rand -hex 24; }
sed -e "s/CHANGE_ME_POSTGRES/$(gen)/" -e "s/CHANGE_ME_REDIS/$(gen)/" .env.example > .env
echo ".env criado (permissão 600) com senhas aleatórias."
