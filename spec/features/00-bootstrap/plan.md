# Plan técnico — 00-bootstrap

> Regla del arnés: este plan fija CONTRATOS y DECISIONES, no código verbatim.
> El Trabajador escribe la implementación dentro de sus `allowed_files`.

## Backend (`backend/`)

- `pyproject.toml` gestionado con **uv 0.13.12**: `[project]` con
  `requires-python = "==3.14.*"` y las dependencias pineadas de
  `tech-stack.md`; dev-deps en `[dependency-groups]`. Lockfile `uv.lock`
  comprometido al repo.
- `config/settings/{base,dev,prod}.py` con django-environ (`DATABASE_URL`,
  `SECRET_KEY` desde entorno).
- **Configuración por entorno (regla del Humano, 2026-12-02):** cero
  contraseñas o llaves hardcodeadas; TODO acceso/llave vive en variables de
  entorno. Convención de archivos: `.env.dev` (desarrollo) y `.env.prod`
  (producción), ambos gitignored; solo se versiona `.env.example`
  (plantilla sin valores). `.env.example` es entregable de TASK-02 y TASK-04.
- **Catálogo de variables de entorno** (fuente única; toda variable nueva se
  registra aquí primero, antes de usarse — mismo principio que
  tech-stack.md con dependencias):

  | Variable | Descripción | dev | prod |
  |---|---|---|---|
  | `DJANGO_SETTINGS_MODULE` | settings activos (config.settings.dev/prod) | sí | sí |
  | `SECRET_KEY` | clave Django | sí | sí |
  | `DATABASE_URL` | conexión PostgreSQL (rol sigot_app) | sí | sí |
  | `DATABASE_URL_MIGRATE` | conexión con rol sigot_migrate (solo migraciones) | sí | sí |
  | `ALLOWED_HOSTS` | hosts permitidos (lista) | sí | sí |
  | `FERNET_KEYS` | llaves de cifrado, separadas por coma (feature 03) | sí | sí |
  | `FILES_STORAGE_ROOT` | raíz del storage local de archivos (feature 03) | sí | sí |
  | `FILE_URL_TTL_SECONDS` | vida de las URL firmadas (default 300) | sí | sí |
  | `POSTGRES_PASSWORD` | contraseña del superusuario del cluster (solo compose) | sí | sí |
  | `SIGOT_APP_DB_PASSWORD` | contraseña del rol sigot_app (init script) | sí | sí |
  | `SIGOT_MIGRATE_DB_PASSWORD` | contraseña del rol sigot_migrate (init script) | sí | sí |

  (SMTP, GeoIP y demás se añadirán a este catálogo en las features 07/09.)
- `config/urls.py`: solo `/api/v1/health/` → JSON `{status, db, version}`;
  `db` ejecuta `SELECT 1`. `version` se lee de settings.
- `pytest` configurado en `pyproject.toml`; `backend/tests/test_smoke.py`
  prueba el health check con la BD de test.
- ruff config en `pyproject.toml` (lint + format).
- `backend/Dockerfile`: `python:3.14-slim`, multi-stage, uv para instalar.

## Frontend (`frontend/`)

- Vite 8 + React 19 + TS 5.9.3 estricto; `@vitejs/plugin-react` 6.3.1.
- Refine 5 mínimo: `<Refine>` con dataProvider propio (axios) apuntando a
  `/api/v1`, react-router 7, MUI 6.5.0 theme básico institucional.
- Página humo `/health`: GET al health check y render del JSON.
- eslint 10 flat config (`@eslint/js` + `typescript-eslint` +
  `eslint-plugin-react-hooks` + `globals`), prettier, vitest configurado.
- `package.json` con versiones EXACTAS (sin `^`); `package-lock.json`
  comprometido.
- `frontend/Dockerfile`: `node:26-alpine`.

## Infra (`infra/`)

- **Flujo de desarrollo 100% dockerizado (decisión del Humano,
  2026-12-02):** db, backend y frontend corren SIEMPRE en contenedores; no se
  requiere Python ni Node instalados en la máquina para trabajar.
- **Python sin virtualenv manual:** dentro de los contenedores las
  dependencias se instalan en la imagen; si algo se corre fuera de Docker,
  `uv sync` crea y usa `.venv/` automáticamente (gitignored). Nadie ejecuta
  `python -m venv` ni activa entornos a mano.
- **Makefile en la raíz** (atajos; la puerta de calidad sigue siendo
  `scripts/verify.sh` — el Makefile solo la invoca, no la duplica):
  `make dev` (compose up), `make down`, `make init-db` (010-roles.sql),
  `make verify` (verify.sh), `make test`, `make lint`, `make migrate`
  (rol sigot_migrate), `make shell`, `make logs`, `make seed`, `make clean`
  (borra volúmenes).
- **Regla:** `docker-compose.yml` lee secretos vía `env_file` / interpolación
  de variables; PROHIBIDO escribir contraseñas o llaves literales en los
  archivos de compose.
- `infra/docker-compose.yml`: servicio `db` con imagen
  `postgis/postgis:17-3.5@sha256:01a6a70e41e6c4467c8f55f6063555ed72db2d6662cd0d571040d42eadaeb6f6`,
  volumen nombrado, healthcheck `pg_isready`.
- `infra/docker-compose.dev.yml`: `backend` (runserver, código montado,
  `depends_on: db healthy`) y `frontend` (vite dev, puerto 5173).
- `infra/db/init/010-roles.sql` **idempotente** (contrato en
  `01-core-tenancy/plan.md` §roles; aquí solo se crea el archivo con ese
  contenido): crea `sigot_app` (LOGIN, sin CREATEDB/SUPERUSER/BYPASSRLS) y
  `sigot_migrate` (LOGIN + CREATEDB, SIN BYPASSRLS), `CREATE EXTENSION IF NOT
  EXISTS postgis` en `template1` y en la BD de la app, y
  `GRANT CREATE, USAGE ON SCHEMA public TO sigot_app` en `template1`.
- El script NO corre por `docker-entrypoint-initdb.d`: se ejecuta
  explícitamente (`psql -f`) en dev y en CI, para que funcione también sobre
  volúmenes existentes.

## verify.sh (orden fijo, fail-fast)

1. `uv run ruff check backend/` y `uv run ruff format --check backend/`
2. `pytest` contra el servicio `db` del compose (`docker compose exec`)
3. `eslint` + `tsc --noEmit` en `frontend/`
4. `npm run build` (frontend)
5. **Deriva de dependencias**: las dependencias DIRECTAS de
   `pyproject.toml` y `package.json` deben existir en
   `spec/constitution/tech-stack.md` con la misma versión exacta.
   Las transitivas no se auditan (las congela el lockfile).

## CI (`.github/workflows/ci.yml`)

Usa **el mismo compose de dev**: `docker compose up -d db` → healthcheck →
`docker compose exec -T db psql -f infra/db/init/010-roles.sql` →
`docker compose run backend uv run pytest` → pasos 1–5 de verify.
Misma ruta de aprovisionamiento en local y CI: cero deriva.

## Convenciones que este feature fija

- Ramas: `feature/NN-slug` (el Humano o quien él designe versiona; los
  agentes NUNCA hacen commit).
- PR requiere CI verde.
- Nada de código fuera de `allowed_files` de la tarea activa.
- Toda discrepancia de dependencias bloquea la tarea y escala con
  `/log-issue` (el Trabajador no cambia versiones).
