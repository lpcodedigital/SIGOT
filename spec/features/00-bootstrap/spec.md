# Feature 00 — Bootstrap (arnés SDD + esqueleto verificable)

## Objetivo

Dejar el repositorio en estado donde CUALQUIER feature posterior se desarrolla
con el ciclo completo: Orquestador escribe spec → Trabajador implementa en
sesión nueva → `verify.sh` valida → CI confirma. Sin pantallas de negocio.

## Alcance (in / out)

**In:**
- Inicialización de git y `.gitignore`.
- Backend Django 5.2 LTS arrancando con settings por entorno (base/dev/prod),
  health check `/api/v1/health/`, ruff + pytest configurados, dependencias
  gestionadas con **uv** (`pyproject.toml` + `uv.lock`).
- Frontend Vite + React 19 + TS + Refine 5 + MUI 6.5.0 con una página humo
  que consume el health check. TAREA HUMO: confirmar el build con las
  versiones pineadas de `tech-stack.md`; ninguna tarea evalúa otra línea de
  MUI ni de Node.
- Infra: `docker-compose.yml` base + override dev con PostgreSQL 17 + PostGIS
  (imagen pineada por digest), backend y frontend. SIN Redis (recorte
  aprobado). Script `infra/db/init/010-roles.sql` idempotente: roles
  `sigot_app` / `sigot_migrate` (SIN BYPASSRLS) y extensión `postgis` en
  `template1` y en la BD de la app.
- `scripts/verify.sh`: puerta única (ver plan §verify). CI en GitHub Actions
  que corre **el mismo compose de dev** (nada de `services:` con init mágico).
- Tarea de prueba de punta a punta: una mejora mínima real ejecutada SOLO
  mediante el ciclo `/start-task` → implementación → verify → `/close-task`.

**Out (explícito):**
- Autenticación, organizaciones, RLS (feature 01 y 02).
- Cualquier modelo de negocio.
- Despliegue a VPS, Caddy, backups (feature 09).

## Criterios de aceptación

- CA-01: `docker compose -f infra/docker-compose.yml -f infra/docker-compose.dev.yml up`
  levanta db (con PostGIS verificado), backend y frontend sin intervención.
- CA-02: `scripts/verify.sh` pasa en local y en CI.
- CA-03: la página humo muestra el JSON del health check (integración real).
- CA-04: `/start-task` y `/close-task` actualizan `current-task.json` (solo
  punteros) y `history.md` recibe entradas append-only con plantilla.
- CA-05: la tarea de prueba recorre TODO → IN_PROGRESS → READY_FOR_REVIEW →
  COMPLETED con verify verde.
- CA-06: `tech-stack.md` contiene toda dependencia instalada, pineada;
  el chequeo de deriva (solo dependencias directas) pasa.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Versión pineada no resuelve en lockfile | El Trabajador NO cambia versiones: bloquea la tarea y escala con `/log-issue` |
| Docker lento en macOS | Volúmenes delegated; verificación temprana en TASK-04 |
| El arnés se vuelve burocracia | `current-task.json` solo punteros; narrativa generada por `/close-task` |
