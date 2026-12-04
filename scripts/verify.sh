#!/usr/bin/env bash
# SIGOT — puerta ÚNICA de calidad (fail-fast).
#
# Pasos (orden fijo, plan 00-bootstrap §verify.sh):
#   1. ruff check + ruff format --check (backend)
#   2. pytest contra la BD del compose
#   3. eslint + tsc --noEmit (frontend)
#   4. npm run build (frontend)
#   5. deriva de dependencias directas vs spec/constitution/tech-stack.md
#   6. cobertura RLS: toda tabla de negocio con ENABLE + FORCE + org_isolation
#
# Todo corre en contenedores (Docker Compose dev): no hace falta Python ni
# Node en el host (decisión del Humano 2026-12-02). El aprovisionamiento de la
# BD (compose up + init idempotente) es la MISMA ruta en local y en CI: cero
# deriva entre entornos.
#
# Uso: bash scripts/verify.sh   (o `make verify`)

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

COMPOSE=(docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml)

if [[ ! -f .env.dev ]]; then
  echo "verify: falta .env.dev — copiar de .env.example y rellenar para dev." >&2
  exit 1
fi

step() { printf '\n\033[1;34m==> %s\033[0m\n' "$1"; }
ok() { printf '\033[1;32mOK\033[0m %s\n' "$1"; }

on_error() {
  local code=$?
  printf '\n\033[1;31mverify: FALLÓ (código %s)\033[0m\n' "$code" >&2
  exit "$code"
}
trap on_error ERR

# ── 0. Aprovisionar BD (idempotente: mismo script que dev y CI) ────────────
step "0/6 Aprovisionando BD (compose + init idempotente)"
"${COMPOSE[@]}" up -d --wait db

attempt=1
until "${COMPOSE[@]}" exec -T db psql -U sigot_admin -d sigot \
  -v ON_ERROR_STOP=1 < infra/db/init/010-roles.sql; do
  if ((attempt >= 15)); then
    echo "verify: no se pudo inicializar la BD tras ${attempt} intentos." >&2
    exit 1
  fi
  attempt=$((attempt + 1))
  echo "verify: la BD aún arranca, reintento ${attempt}…"
  sleep 2
done

# ── 1. ruff (lint + format) ────────────────────────────────────────────────
step "1/6 ruff check + ruff format --check (backend)"
"${COMPOSE[@]}" run --rm --no-deps backend ruff check backend/
"${COMPOSE[@]}" run --rm --no-deps backend ruff format --check backend/
ok "ruff"

# ── 2. pytest (backend, contra la BD del compose) ──────────────────────────
# pytest-django crea una BD de test: usa el rol sigot_migrate (CREATEDB).
step "2/6 pytest (backend contra la BD del compose)"
"${COMPOSE[@]}" run --rm backend sh -c \
  'DATABASE_URL="$DATABASE_URL_MIGRATE" python -m pytest'
ok "pytest"

# ── 3. eslint + tsc --noEmit (frontend) ────────────────────────────────────
step "3/6 eslint + tsc --noEmit (frontend)"
"${COMPOSE[@]}" run --rm --no-deps frontend npm run lint
"${COMPOSE[@]}" run --rm --no-deps frontend npm run typecheck
ok "eslint + tsc"

# ── 4. npm run build (frontend) ────────────────────────────────────────────
step "4/6 npm run build (frontend)"
"${COMPOSE[@]}" run --rm --no-deps frontend npm run build
ok "build"

# ── 5. Deriva de dependencias directas vs tech-stack.md ────────────────────
# Solo se auditan las dependencias DIRECTAS de pyproject.toml y package.json;
# las transitivas las congela el lockfile. Se ejecuta con Python dentro del
# contenedor (sin depender del Python del host) montando el repo en /repo.
step "5/6 Deriva de dependencias directas vs tech-stack.md"
"${COMPOSE[@]}" run --rm --no-deps -T -v "$REPO_ROOT:/repo:ro" backend \
  python - <<'PY'
import json
import re
import sys
import tomllib
from pathlib import Path

REPO = Path("/repo")


def norm(name: str) -> str:
    """Normaliza nombres: quita extras (psycopg[binary] -> psycopg), minúsculas."""
    name = re.sub(r"\[[^\]]*\]", "", name.strip())
    return name.strip().lower()


def parse_tech_stack(text: str) -> dict:
    """Extrae {nombre_normalizado: versión} de las tablas markdown."""
    table: dict = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        name_cell, version_cell = cells[0], cells[1]
        if not name_cell or set(name_cell) <= set("-: "):
            continue
        if name_cell.lower() in {"dependencia", "herramienta", "pieza"}:
            continue
        if "versi" in version_cell.lower():
            continue
        # Celdas tipo "react / react-dom" declaran varias dependencias.
        names = name_cell.split(" / ") if " / " in name_cell else [name_cell]
        for name in names:
            key = norm(name)
            if key:
                table[key] = version_cell.strip()
    return table


def parse_python_spec(spec: str):
    """Devuelve (nombre, versión) de 'paquete[extra]==X.Y.Z' o None si no está pineada."""
    match = re.match(
        r"^([A-Za-z0-9_.\-]+)\s*(?:\[[^\]]*\])?\s*==\s*([0-9][^\s;,]*)", spec.strip()
    )
    return (match.group(1), match.group(2)) if match else None


def main() -> int:
    tech = parse_tech_stack(
        (REPO / "spec/constitution/tech-stack.md").read_text(encoding="utf-8")
    )

    deps = []  # (fuente, nombre, versión | None)

    pyproject = tomllib.loads(
        (REPO / "pyproject.toml").read_text(encoding="utf-8")
    )
    for spec in pyproject.get("project", {}).get("dependencies", []):
        parsed = parse_python_spec(spec)
        if parsed is None:
            deps.append((f"pyproject.toml dependencies [{spec}]", spec, None))
        else:
            deps.append(
                (f"pyproject.toml dependencies [{spec}]", parsed[0], parsed[1])
            )
    for spec in pyproject.get("dependency-groups", {}).get("dev", []):
        parsed = parse_python_spec(spec)
        if parsed is None:
            deps.append((f"pyproject.toml dev [{spec}]", spec, None))
        else:
            deps.append((f"pyproject.toml dev [{spec}]", parsed[0], parsed[1]))

    pkg = json.loads((REPO / "frontend/package.json").read_text(encoding="utf-8"))
    for section in ("dependencies", "devDependencies"):
        for name, version in pkg.get(section, {}).items():
            deps.append((f"frontend/package.json {section}", name, str(version)))

    errors = []
    for source, name, version in deps:
        key = norm(name)
        if version is None:
            errors.append(f"{name}: no está pineada con '==X.Y.Z' [{source}]")
        elif key not in tech:
            errors.append(f"{name} {version}: ausente en tech-stack.md [{source}]")
        elif tech[key] != version:
            errors.append(
                f"{name}: manifiesto {version} ≠ tech-stack {tech[key]} [{source}]"
            )

    if errors:
        print("Deriva de dependencias detectada:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        print(
            "El Trabajador NO cambia versiones: escalar con /log-issue; "
            "solo el Orquestador actualiza tech-stack.md.",
            file=sys.stderr,
        )
        return 1

    print(
        f"Sin deriva: {len(deps)} dependencias directas coinciden exactamente "
        "con tech-stack.md."
    )
    return 0


sys.exit(main())
PY
ok "sin deriva de dependencias"

# ── 6. Cobertura RLS (pg_policies) ─────────────────────────────────────────
# Toda tabla de negocio con columna organization_id (más core_organization)
# debe tener ENABLE + FORCE ROW LEVEL SECURITY y la política org_isolation. Se
# migra la BD dev con el rol de DDL para que el esquema exista incluso si el
# volumen está nuevo (misma ruta que CI).
step "6/6 Cobertura RLS (pg_policies)"
"${COMPOSE[@]}" run --rm --no-deps -T backend \
  python - <<'PY'
import os
import sys

import django

os.environ["DATABASE_URL"] = os.environ["DATABASE_URL_MIGRATE"]
django.setup()

from django.core.management import call_command
from django.db import connection

call_command("migrate", interactive=False, verbosity=0)

TENANT_TABLES_SQL = """
WITH tenant_tables AS (
    SELECT c.table_name
    FROM information_schema.columns c
    WHERE c.table_schema = current_schema()
      AND c.column_name = 'organization_id'
    UNION
    SELECT 'core_organization'
)
SELECT t.table_name,
       (p.policyname IS NOT NULL) AS has_policy,
       COALESCE(cls.relrowsecurity, false) AS rls_enabled,
       COALESCE(cls.relforcerowsecurity, false) AS rls_forced
FROM tenant_tables t
LEFT JOIN pg_policies p
       ON p.schemaname = current_schema()
      AND p.tablename = t.table_name
      AND p.policyname = 'org_isolation'
LEFT JOIN pg_class cls
       ON cls.relname = t.table_name
      AND cls.relnamespace = current_schema()::regnamespace
ORDER BY t.table_name
"""

with connection.cursor() as cursor:
    cursor.execute(TENANT_TABLES_SQL)
    rows = cursor.fetchall()

if not rows:
    print("Cobertura RLS: no se encontraron tablas de negocio.", file=sys.stderr)
    sys.exit(1)

problems = []
for table, has_policy, rls_enabled, rls_forced in rows:
    if not has_policy:
        problems.append(f"{table}: falta la política org_isolation")
    if not rls_enabled:
        problems.append(f"{table}: falta ENABLE ROW LEVEL SECURITY")
    if not rls_forced:
        problems.append(f"{table}: falta FORCE ROW LEVEL SECURITY")

if problems:
    print("Cobertura RLS incompleta:", file=sys.stderr)
    for problem in problems:
        print(f"  - {problem}", file=sys.stderr)
    sys.exit(1)

print(f"Cobertura RLS: {len(rows)} tablas de negocio con org_isolation + FORCE.")
PY
ok "cobertura RLS"

printf '\n\033[1;32m✔ verify OK\033[0m\n'
