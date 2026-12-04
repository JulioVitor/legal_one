#!/usr/bin/env python3
"""Validação ESTÁTICA da Etapa 2.0 (não substitui subir os containers).

Verifica: sintaxe do compose, variáveis referenciadas x .env.example, portas só em
127.0.0.1, healthchecks, ausência de segredos literais, JSON do frontend e sintaxe do Nginx.
Requer PyYAML (sudo dnf install python3-pyyaml).
"""
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML não encontrado: sudo dnf install python3-pyyaml")

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []


def check(cond: bool, msg: str) -> None:
    print(("  [OK]   " if cond else "  [FALHA] ") + msg)
    if not cond:
        errors.append(msg)


compose_text = (ROOT / "docker-compose.yml").read_text()
compose = yaml.safe_load(compose_text)
env_example = (ROOT / ".env.example").read_text()
env_vars = {m.group(1) for m in re.finditer(r"^#?\s*([A-Z][A-Z0-9_]*)=", env_example, re.M)}

services = compose["services"]
check(set(services) == {"postgres", "redis", "backend", "frontend", "nginx"}, "serviços esperados presentes")

# Variáveis ${VAR} usadas no compose precisam existir no .env.example
used = set(re.findall(r"\$\{([A-Z][A-Z0-9_]*)", compose_text))
missing = sorted(used - env_vars)
check(not missing, f"toda variável do compose está no .env.example (faltando: {missing})")

# Portas publicadas somente em loopback
for name, svc in services.items():
    for port in svc.get("ports", []):
        check(str(port).startswith("127.0.0.1:"), f"{name}: porta {port} publicada só em 127.0.0.1")

check("ports" not in services["redis"], "redis não publica portas")
check("ports" not in services["backend"], "backend não publica portas")

# Healthchecks
for name, svc in services.items():
    if name != "nginx":
        check("healthcheck" in svc, f"{name}: healthcheck definido")

# Ordem de subida
check(services["backend"]["depends_on"]["postgres"]["condition"] == "service_healthy", "backend espera postgres saudável")
check(services["backend"]["depends_on"]["redis"]["condition"] == "service_healthy", "backend espera redis saudável")
check(services["nginx"]["depends_on"]["backend"]["condition"] == "service_healthy", "nginx espera backend saudável")

# Segredos: nenhum valor literal para senhas no compose
for name, svc in services.items():
    env = svc.get("environment", {}) or {}
    for k, v in env.items():
        if "PASSWORD" in k:
            check(str(v).startswith("${"), f"{name}.{k} vem de variável, não literal")

# Placeholders do .env.example são substituíveis
check("CHANGE_ME_POSTGRES" in env_example and "CHANGE_ME_REDIS" in env_example, ".env.example tem placeholders de senha")
check(not re.search(r"^(POSTGRES|REDIS)_PASSWORD=(?!CHANGE_ME)\S+", env_example, re.M), ".env.example sem senha real")

# SELinux: bind mounts com :Z
for name in ("backend", "frontend", "nginx"):
    vols = services[name].get("volumes", [])
    check(all(":Z" in v or ",Z" in v for v in vols), f"{name}: bind mounts com rótulo SELinux (:Z)")

# Frontend: JSONs válidos
for f in ("package.json", "tsconfig.json"):
    try:
        json.loads((ROOT / "frontend" / f).read_text())
        check(True, f"frontend/{f} é JSON válido")
    except json.JSONDecodeError as exc:
        check(False, f"frontend/{f} inválido: {exc}")

# Nginx: chaves balanceadas e diretivas essenciais
conf = (ROOT / "infra/nginx/default.conf").read_text()
check(conf.count("{") == conf.count("}"), "nginx: chaves balanceadas")
check(conf.count(";") > 10 and "proxy_pass http://backend:8000;" in conf, "nginx: proxy da API configurado")
check("server_tokens off;" in conf, "nginx: server_tokens off")

# Requisitos pinados
for line in (ROOT / "backend/requirements.txt").read_text().split():
    check("==" in line, f"requirements fixado: {line}")

print()
if errors:
    print(f"{len(errors)} verificação(ões) falharam.")
    sys.exit(1)
print("Validação estática: todas as verificações passaram.")
