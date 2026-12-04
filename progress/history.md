# Bitácora de Progreso — SIGOT

> Append-only: solo crece hacia abajo. Las entradas de tarea las genera
> `/close-task` con plantilla; las decisiones del Humano van fechadas.

## 2026-12-02 — Fundacional (Orquestador)

- Constitución escrita y aprobada por el Humano: `spec/constitution/mission.md`,
  `roadmap.md` (features 00–10, sin cronograma: cadena de dependencias con
  puertas), `tech-stack.md` (dependencias pineadas, verificadas contra
  PyPI/npm/Docker Hub/endoflife el 02-dic-2026).
- Specs escritos: `00-bootstrap`, `01-core-tenancy`, `02-core-auth`,
  `03-core-soporte`, `04-prensa-directorio`, `05-prensa-pagos`
  (spec + plan + task cada uno). Features 06–10 se redactan por regla de
  bloqueo al cerrar las anteriores.
- **Decisiones del Humano (2026-12-02):** stack Django 5.2 LTS + DRF + React 19
  + Refine 5 + MUI 6.5.0; multi-tenant con RLS falla cerrada y SIN BYPASSRLS
  en ningún rol; refresh JWT en cookie HttpOnly con blacklist en BD; sin Redis
  en v1; geo solo Yucatán hasta feature 08; invitación por comando hasta
  feature 07; arnés con gates por riesgo (humano/auto) y auditoría de solo
  lectura por feature; plans sin código verbatim (contratos y decisiones).
- Estado: `00-bootstrap` lista para iniciar TASK-01.

## 2026-12-02 — Ajuste (Orquestador)

- **Decisión del Humano (2026-12-02):** el `.gitignore` es decisión de
  planeación, no de implementación. Lo escribió el Orquestador (cubre
  secretos, Python/uv, Node/Vite, uploads locales, dumps de BD, OS/editor).
- TASK-01 de `00-bootstrap` ajustada: ya no crea el `.gitignore`; queda como
  tarea de pura verificación del arnés (`allowed_files: []`).

## 2026-12-02 — Gestión de secretos (Orquestador)

- **Decisión del Humano (2026-12-02):** cero contraseñas/llaves hardcodeadas;
  todo acceso vive en variables de entorno, con `.env.dev` y `.env.prod`
  (ambos gitignored; solo se versiona `.env.example`).
- Ajustes aplicados: (1) `00-bootstrap/plan.md` incorpora el **catálogo de
  variables de entorno** como fuente única (toda variable nueva se registra
  ahí primero, mismo principio que tech-stack.md con dependencias); (2)
  regla explícita: compose lee secretos por `env_file`, prohibidos valores
  literales; (3) roadmap, feature 09: `.env.prod` vive solo en el VPS
  (chmod 600, fuera de repo y CI) y su respaldo seguro junto con FERNET_KEYS
  entra al checklist de backups.

## 2026-12-02 — Tooling de desarrollo (Orquestador)

- **Decisión del Humano (2026-12-02):** (1) `Makefile` en la raíz como chuleta
  de comandos (dev, down, init-db, verify, test, lint, migrate, shell, logs,
  seed, clean); es solo atajo — la puerta de calidad sigue siendo
  `scripts/verify.sh`. (2) Desarrollo 100% dockerizado: no se requiere Python
  ni Node en la máquina. (3) Python SIN virtualenv manual: las dependencias
  viven en la imagen; fuera de Docker, `uv sync` gestiona `.venv/` solo.
- Ajustes: `00-bootstrap/plan.md` (sección Makefile + reglas de tooling) y
  `00-bootstrap/task.md` (TASK-04 suma `Makefile` a sus allowed_files).

## 2026-12-02 — Fix del arnés: arranque en frío (Orquestador)

- **Hallazgo (reportado por el Humano):** `/start-task` no contemplaba el caso
  `tarea_activa: null` / `estado: IDLE` (arranque en frío); un agente estricto
  se quedaba parado. Corregido: el comando toma la primera tarea en `TODO`
  del `task.md` apuntado por el puntero.
- `close-task.md` aclarado: en `gate: auto` copia a `current-task.json` el id
  y `allowed_files` de la siguiente tarea en `TODO`.
- Nota operativa registrada: en la TUI de opencode, elegir un comando del
  autocompletado solo lo inserta en la caja de texto; hace falta un segundo
  Enter para enviarlo.

## 2026-12-02 — 00-bootstrap TASK-01 (Trabajador)

- Entregable: arnés verificado — repo git inicializado y presentes `AGENTS.md`,
  `.gitignore`, `spec/`, `progress/`, `.opencode/command/`; `current-task.json`
  es JSON válido. Tarea de pura verificación: sin cambios de archivos de producto.
- Verify: `scripts/verify.sh` aún no existe (lo entrega TASK-05), por lo que se
  ejecutó el verify propio de la tarea: `git rev-parse --is-inside-work-tree`
  → `true`; existencia de `AGENTS.md`/`.gitignore`/`spec`/`progress`/
  `.opencode/command` → OK; `json.load` sobre `progress/current-task.json` →
  válido.
- Archivos: ninguno de producto. Solo bookkeeping del ciclo:
  `progress/current-task.json` y `spec/features/00-bootstrap/task.md`
  (por `/start-task` y `/close-task`).
- Desviaciones: ninguna. Nota: por el orden del bootstrap TASK-01 precede a la
  creación de `verify.sh`, así que su verify se define en la propia tarea.

## 2026-12-03 — ISSUE (00-bootstrap TASK-02)

- Hallazgo: `plan.md` declaraba `.env.example` entregable de TASK-02 pero no
  estaba en `allowed_files`; corregido por el Orquestador el 2026-12-03
  (añadido a `allowed_files` de TASK-02).
- Impacto: deuda de proceso (inconsistencia plan/task); no bloquea la tarea.
- Propuesta: mantener plan y `allowed_files` alineados al escribir tareas.
- Estado: resuelto por el Orquestador el 2026-12-03.

## 2026-12-03 — 00-bootstrap TASK-02 (Trabajador)

- Entregable: proyecto Django con uv (Python `==3.14.*`) y deps exactas de
  `tech-stack.md`; settings base/dev/prod con django-environ (secretos solo
  por entorno); `/api/v1/health/` con `SELECT 1` y `version` desde settings;
  `test_smoke.py`; ruff; `.env.example` (plantilla sin valores) y
  `backend/Dockerfile` multi-stage.
- Verify: `uv run ruff check backend/` → OK; `uv run ruff format --check
  backend/` → 12 files formatted; `uv run pytest` → 1 passed (PostgreSQL
  temporal en contenedor, ya que el compose llega en TASK-04); `manage.py
  check` → 0 issues.
- Archivos: `pyproject.toml`, `uv.lock`, `.env.example`, `backend/Dockerfile`,
  `backend/manage.py`, `backend/config/` (settings base/dev/prod, urls, views,
  wsgi, asgi), `backend/tests/test_smoke.py`; bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/00-bootstrap/task.md`.
- Desviaciones: ninguna de producto. Nota: `.env.example` se añadió tras la
  corrección del Orquestador del 2026-12-03 (ver ISSUE arriba). `verify.sh`
  aún no existe (TASK-05); se ejecutó el verify propio de la tarea.

## 2026-12-03 — 00-bootstrap TASK-03 (Trabajador)

- Entregable: frontend Vite 8 + React 19 + Refine 5 + MUI 6.5.0 con
  `dataProvider` propio sobre axios, página `/health` que consume
  `/api/v1/health/`, layout MUI institucional, eslint 10 flat config, prettier,
  vitest, TS 5.9.3 estricto; `package.json` con versiones EXACTAS de
  `tech-stack.md` y `package-lock.json` comprometido.
- Verify: `scripts/verify.sh` aún no existe (TASK-05), así que se ejecutaron
  los pasos propios de la tarea con Node 26.14.0 (contenedor
  `node:26-alpine`): `eslint .` → OK; `tsc --noEmit` → OK; `vitest run` →
  3/3 passed; `npm run build` → OK (878 kB, warning de tamaño de chunk, no
  error); `prettier --check .` → OK. Deriva de dependencias directas contra
  `tech-stack.md` → sin discrepancias.
- Archivos: `frontend/package.json`, `frontend/package-lock.json`,
  `frontend/index.html`, `frontend/tsconfig.json`, `frontend/vite.config.ts`,
  `frontend/eslint.config.js`, `frontend/.prettierrc.json`,
  `frontend/.prettierignore`, `frontend/.gitignore`,
  `frontend/src/App.tsx`, `frontend/src/main.tsx`,
  `frontend/src/dataProvider.ts`, `frontend/src/dataProvider.test.ts`,
  `frontend/src/lib/api.ts`, `frontend/src/pages/Health.tsx`,
  `frontend/src/vite-env.d.ts`; se eliminó `frontend/.gitkeep`. Bookkeeping:
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/00-bootstrap/task.md`.
- Desviaciones: ninguna de producto. Nota: `verify.sh` llega en TASK-05; se
  ejecutó el verify propio de la tarea (mismo criterio que TASK-01/TASK-02).

## 2026-12-03 — 00-bootstrap TASK-04 (Trabajador)

- Corrección dentro de TASK-04. **Decisión del Humano (2026-12-03):** exponer
  la BD solo para desarrollo. Se añadió `db.ports` en
  `infra/docker-compose.dev.yml`. El bind exacto `127.0.0.1:5432:5432` no fue
  posible porque el host tiene un PostgreSQL 16 nativo
  (`/Library/PostgreSQL/16`, PID 325) escuchando en `*:5432`; por nueva
  autorización del Humano (2026-12-03) se usó el puerto alterno loopback
  `127.0.0.1:5433:5432`. No se tocó `infra/docker-compose.yml` ni
  `infra/db/init/010-roles.sql`.
- Entregable: compose dev con `db` expuesto en loopback `127.0.0.1:5433->5432`;
  resto de TASK-04 intacto (db PostGIS pineada por digest, init idempotente,
  backend/frontend contra la db, `Makefile`).
- Verify: `down -v` + `make init-db` desde cero y segunda ejecución idempotente
  → OK; `PostGIS_Version()` → 3.5; roles `sigot_app` (sin
  CREATEDB/SUPERUSER/BYPASSRLS) y `sigot_migrate` (CREATEDB, sin BYPASSRLS);
  `GET /api/v1/health/` → `{"status":"ok","db":"ok","version":"0.1.0"}`;
  acceso TCP con el cliente PostgreSQL 16 del host por `127.0.0.1:5433` → OK.
  `docker compose ps`: `sigot-db-1 ... 127.0.0.1:5433->5432/tcp`.
- Archivos: `infra/docker-compose.dev.yml`; bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/00-bootstrap/task.md`.
- Desviaciones: puerto `5433` en lugar de `5432` (autorizado por el Humano
  2026-12-03 por conflicto con el PostgreSQL 16 local). `scripts/verify.sh`
  todavía no existe (TASK-05), por lo que se ejecutó el verify propio de
  TASK-04. Gate humano → `READY_FOR_REVIEW`; no se marca COMPLETED.

## 2026-12-03 — Aprobación del Humano (00-bootstrap TASK-04)

- **Decisión del Humano (2026-12-03):** aprueba TASK-04 (Docker Compose dev +
  init de BD). Se marca COMPLETED. Observación registrada: `scripts/verify.sh`
  aún no existe (lo entrega TASK-05), por lo que el verify usado fue el propio
  de TASK-04 (arranque limpio + init idempotente + PostGIS + roles + health).
- Estado: TASK-04 COMPLETED; siguiente TASK-05 (verify.sh + CI), `gate:
  humano`. Puede iniciarse con `/start-task`.

## 2026-12-03 — 00-bootstrap TASK-05 (Trabajador)

- Entregable: `scripts/verify.sh` (puerta única fail-fast, 5 pasos del plan:
  aprovisionamiento idempotente de BD + ruff + pytest contra la BD del compose
  + eslint/tsc + build + deriva de dependencias directas vs `tech-stack.md`
  ejecutada en contenedor) y `.github/workflows/ci.yml` (job `verify` con la
  misma ruta compose dev + init + `verify.sh`, `.env.dev` sintético en CI, logs
  en fallo y protección de rama documentada en comentario).
- Verify: `scripts/verify.sh` verde — ruff OK; pytest 1 passed; eslint + tsc
  OK; build OK (878.87 kB); deriva "Sin deriva: 44 dependencias directas".
  YAML del workflow validado (job `verify`, 5 steps). Evidencia local
  equivalente: aún no hay remoto/PR, por lo que no hay CI de GitHub que
  ejecutar (se anota aquí, conforme a la tarea).
- Archivos: `scripts/verify.sh`, `.github/workflows/ci.yml`; bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/00-bootstrap/task.md`.
- Desviaciones: el init de BD se aplica por stdin
  (`psql < infra/db/init/010-roles.sql`) en verify.sh y en CI en lugar de
  `-f /opt/sigot/init/010-roles.sql`, porque bajo Docker Desktop el bind-mount
  de `infra/db/init` aparece vacío dentro del contenedor. Es funcionalmente
  idéntico (mismo script, idempotente) y más robusto en local y CI. Gate
  humano (config) → `READY_FOR_REVIEW`.

## 2026-12-03 — Aprobación del Humano (00-bootstrap TASK-05)

- **Decisión del Humano (2026-12-03):** aprueba TASK-05 (verify.sh + CI) con la
  desviación del init por stdin. Se marca COMPLETED.
- Estado: TASK-05 COMPLETED; siguiente TASK-06 (tarea de punta a punta + cierre
  de feature), `gate: humano (cierre de feature)`. Puede iniciarse con
  `/start-task`.
