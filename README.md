# LegalOne

SaaS de gestão para advogados e escritórios, da ByteSolutions. Arquitetura e decisões: [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md).

**Estado atual: Etapa 2.0 (infraestrutura de desenvolvimento).** Ainda não há funcionalidades de negócio: apenas PostgreSQL, Redis, backend (`/api/health`), frontend mínimo e Nginx.

## 1. Pré-requisitos (Fedora)

Docker Engine + Docker Compose (plugin v2). **Não use Podman** como padrão neste projeto.

```bash
# Se existir, remova o pacote que redireciona "docker" para o Podman:
rpm -q podman-docker && sudo dnf remove podman-docker

# Instalação oficial (confira os passos atuais em https://docs.docker.com/engine/install/fedora/):
sudo dnf -y install dnf-plugins-core
sudo dnf config-manager addrepo --from-repofile=https://download.docker.com/linux/fedora/docker-ce.repo   # Fedora 41+ (dnf5)
sudo dnf install docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker $USER      # saia e entre na sessão novamente
docker compose version
```

Atenção: pertencer ao grupo `docker` equivale a ter acesso root à máquina. Use apenas em máquina de desenvolvimento própria.

Também necessários: `make`, `curl`, `openssl` (`sudo dnf install make curl openssl`).

## 2. Primeira execução

```bash
make init      # cria o .env com senhas aleatórias (não sobrescreve um .env existente)
make config    # valida o docker-compose.yml
make up        # constrói e sobe tudo (a primeira vez demora: baixa imagens e instala dependências do frontend)
make smoke     # verificação ponta a ponta
```

Abra <http://127.0.0.1:8080>. Documentação interativa da API (somente em desenvolvimento): <http://127.0.0.1:8080/api/docs>.

Comandos úteis: `make ps`, `make logs`, `make down`, `make test` (backend, dentro do container), `make test-unit` (sem dependências), `make validate` (checagem estática, requer `python3-pyyaml`).

## 3. Portas e segurança em desenvolvimento

| Serviço | Acesso no host |
|---|---|
| Nginx (ponto de entrada) | `127.0.0.1:8080` |
| PostgreSQL | `127.0.0.1:5433` (evita colisão com um PostgreSQL local na 5432; use no DBeaver) |
| Redis, backend, frontend | não publicados (só na rede do Compose) |

Tudo é publicado apenas em `127.0.0.1`. Senhas ficam no `.env` (ignorado pelo Git); nenhum segredo está no código nem no `docker-compose.yml`. Se uma variável obrigatória faltar, o Compose e o backend se recusam a subir.

## 4. Fedora: SELinux e permissões

- SELinux permanece ativo. Os bind mounts do código usam o sufixo `:Z` (rotulagem privada).
- O container do backend roda como usuário `uid 1000` (o primeiro usuário do Fedora costuma ser 1000; confira com `id -u`). Se o seu uid for outro, os volumes de código podem não ser graváveis pelo container.
- Se os containers ficarem sem rede/DNS, o problema costuma ser a interação Docker × `firewalld`. Consulte a documentação do Docker para Fedora; não desative o firewall.

## 5. Estrutura

```
backend/    FastAPI (app/core: config, dsn, health) + tests/
frontend/   Vite + React + TypeScript (página mínima de estado)
infra/      nginx/default.conf
scripts/    init-env.sh, smoke_test.sh, validate_stage_2_0.py
docs/       ARQUITETURA.md
```

## 6. Dependências e travamento de versões

- `backend/requirements.txt`: versões fixadas.
- Frontend: o primeiro `make up` gera `frontend/package-lock.json`. **Versione esse arquivo** para builds reprodutíveis.
- Antes de qualquer implantação, rodar auditoria de dependências (`pip-audit`, `npm audit`).

## 7. O que ainda não existe (por decisão de escopo)

Armazenamento S3 (pendência P4), `docker-compose.prod.yml` (pendência P5), Tailwind e demais bibliotecas do frontend (Etapa 2.5), banco/migrations (2.1), autenticação (2.3). Veja `docs/ARQUITETURA.md`, seções 13 e 14.
