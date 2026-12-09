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

## 2026-12-03 — ISSUE (00-bootstrap TASK-06)

- Hallazgo: la "mejora mínima real" que TASK-06 describe como entregable
  (health devuelve `version` desde settings y la página humo la muestra) ya
  estaba implementada y committeada antes de iniciar la tarea: `version` vino
  en TASK-02 (`backend/config/settings/base.py:25`,
  `backend/config/views.py:21`) y su render en TASK-03
  (`frontend/src/pages/Health.tsx:87`, ruta en `frontend/src/App.tsx:30`). El
  smoke test ya valida `payload["version"]` (`backend/tests/test_smoke.py:14`).
- Impacto: riesgo futuro / deuda de planeación — TASK-06 no puede aportar un
  cambio de producto nuevo sin duplicar o desviarse del entregable escrito.
- Propuesta: (a) el Orquestador reescriba el entregable de TASK-06 que
  reemplace al ya cumplido (marcando `**supersede**`), o (b) se acepte la
  implementación previa como cumplida y TASK-06 sirva solo como recorrido del
  ciclo de punta a punta. Requiere decisión del Humano/Orquestador.
- Estado: pendiente de decisión del Humano.

## 2026-12-03 — 00-bootstrap TASK-06 (Trabajador)

- Entregable: la mejora descrita (health devuelve `version` desde settings y la
  página humo lo muestra) ya estaba presente desde TASK-02/03, por lo que en
  TASK-06 no hubo código de producto nuevo que escribir; se verificó la
  integración completa del ciclo. Desfase registrado como ISSUE arriba.
- Verify: `scripts/verify.sh` verde — ruff OK; pytest 1 passed; eslint + tsc
  OK; build OK (878.87 kB); deriva "Sin deriva: 44 dependencias directas".
- Archivos: sin cambios de producto (`backend/config/`,
  `frontend/src/pages/` intactos); bookkeeping `progress/current-task.json`,
  `progress/history.md`, `spec/features/00-bootstrap/task.md`.
- Desviaciones: TASK-06 no aportó cambio de producto (entregable ya cumplido
  antes de la tarea); a la espera de decisión Humano/Orquestador vía ISSUE.
  Gate humano (cierre de feature) → `READY_FOR_REVIEW`; no se marca COMPLETED.

## 2026-12-03 — Aprobación del Humano (00-bootstrap TASK-06)

- **Decisión del Humano (2026-12-03):** aprueba el cierre de TASK-06. Sobre el
  ISSUE, ante la aprobación se resuelve por la opción no destructiva **(b)**: se
  acepta la implementación previa (TASK-02/03) como cumplimiento del entregable
  y TASK-06 vale como recorrido del ciclo de punta a punta; NO se reescribe el
  spec ni se reintroduce trabajo duplicado.
- Estado: TASK-06 apta para `COMPLETED` una vez emitido el veredicto del
  Revisor.

## 2026-12-03 — Auditoría de cierre 00-bootstrap (Revisor, solo lectura)

- Verify completo: `scripts/verify.sh` verde en dos ejecuciones consecutivas
  (BD+init idempotente, ruff, pytest 1 passed, eslint+tsc, build 878.87 kB,
  deriva "44 dependencias directas coinciden").
- Acotamiento del diff (feature vs scaffold `6b7f6a9`): todo el código de
  producto cae en los `allowed_files` acumulados (backend/, frontend/, infra/,
  pyproject.toml, uv.lock, .env.example, Makefile, scripts/verify.sh,
  .github/workflows/). Cambios extra: `.opencode/command/{start,close}-task.md`
  (arnés del Orquestador; no es código de producto ni deps/config) y
  bookkeeping (`progress/`, `spec/features/00-bootstrap/task.md`).
- Dependencias/config: cero deps fuera de `tech-stack.md` (paso 5 de verify);
  sin secretos hardcodeados (plan §Backend respetado).
- Checklist: CA-01 OK (compose dev + PostGIS, evidencia TASK-04); CA-02 OK
  local (CI sin remoto/PR, documentado en TASK-05); CA-03 OK (Health.tsx
  renderiza status/db/version, ruta en App.tsx); CA-04 OK (start/close-task
  actualizan punteros + history append-only); CA-05 OK (TASK-06 recorrió
  TODO→IN_PROGRESS→READY_FOR_REVIEW→COMPLETED con verify verde); CA-06 OK
  (44 deps pineadas sin deriva).
- **Veredicto: VERDE.** Observación no bloqueante: dos archivos de arnés
  (`.opencode/command/*`) cambiaron fuera del código de producto; justificable
  por el rol Orquestador, sin efecto en deps/config.

## 2026-12-03 — Cierre de feature 00-bootstrap (métricas y proceso)

- Métricas (aproximadas, ley 12): tokens ~20–30k (estimado, no instrumentado);
  tiempo ~1 sesión de trabajo intensa; subtareas de corrección: 1 (TASK-04,
  puerto 5433 por conflicto con PostgreSQL local, autorizado por el Humano);
  1 ISSUE de planeación resuelto (TASK-06 entregable ya cumplido).
- Mejora de proceso aplicada: puerta única `scripts/verify.sh` fail-fast
  (compose+init+lint+test+build+deriva) y gate por riesgo con `READY_FOR_REVIEW`
  para humano. Medición: verify corre 6 gates en un solo comando (~20–40 s con
  contenedores en caliente), evitando chequeos manuales ad hoc.
- Estado: **feature 00-bootstrap CERRADA** (auditoría verde + aprobación del
  Humano). Siguiente: 01-core-tenancy (el Orquestador puede generar su `plan.md`
  conforme a la ley 11, ya desbloqueada).

## 2026-12-03 — ISSUE (01-core-tenancy TASK-01)

- Hallazgo: `pyproject.toml` fija `testpaths = ["backend/tests"]`, por lo que
  `scripts/verify.sh` (paso 2, `python -m pytest` sin argumentos) NO recoge los
  tests de `backend/apps/core/tests/`; solo ejecuta el smoke test. Los 6 tests
  de TASK-01 pasan al invocarlos explícitamente, pero quedan fuera de la puerta
  única.
- Impacto: riesgo futuro / deuda de arnés — los tests de modelo y la cobertura
  RLS (`pg_policies`) de la feature no son validados por verify mientras vivan
  bajo la app.
- Propuesta: que el Orquestador ajuste la recolección (p. ej. cambiar
  `testpaths` o que el paso pytest de `verify.sh` invoque `backend/tests` y
  `backend/apps/core/tests`). Por instrucción del Humano NO se tocó TASK-05 ni
  configuración; lo asume el Orquestador.
- Estado: pendiente de decisión del Humano/Orquestador.

## 2026-12-03 — 01-core-tenancy TASK-01 (Trabajador)

- Entregable: app `core` (`apps.core`) con `Organization` (UUID, config JSONB
  validada en `clean()` con claves `regla_cuadre`/`estado_parcial`, slug único,
  timestamps) y `User` custom mínimo (`AbstractBaseUser` + `PermissionsMixin`,
  email `USERNAME_FIELD`, FK `organization` PROTECT, roles admin/editor/visor);
  `AUTH_USER_MODEL = "core.User"`; settings de TEST DB creada por
  `sigot_migrate`; migración `0001_initial` con `ENABLE`+`FORCE ROW LEVEL
  SECURITY` y política `org_isolation` en `core_organization` (por `id`) y
  `core_user` (por `organization_id`); tests de modelo y de `pg_policies`.
- Verify: `scripts/verify.sh` verde (ruff, pytest 1 passed, eslint+tsc, build
  878.87 kB, deriva 44 deps). `makemigrations --check` sin cambios. Tests de la
  app ejecutados aparte: 6 passed. (Hallazgo registrado como ISSUE: verify no
  recoge `backend/apps/core/tests/` por `testpaths`.)
- Archivos: `backend/apps/core/` (`__init__.py`, `apps.py`, `models.py`,
  `migrations/__init__.py`, `migrations/0001_initial.py`, `tests/__init__.py`,
  `tests/test_models.py`), `backend/config/settings/base.py`; bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/01-core-tenancy/task.md`.
- Desviaciones: tests bajo `backend/apps/core/tests/` porque `backend/tests/`
  no está en `allowed_files` de TASK-01; consecuencia registrada en el ISSUE.
  Sin otras desviaciones. Gate humano (migraciones/DDL) →
  `READY_FOR_REVIEW`; no se marca COMPLETED.

## 2026-12-03 — Aprobación del Humano (01-core-tenancy TASK-01)

- **Decisión del Humano (2026-12-03):** aprueba TASK-01 (modelos
  `Organization`/`User` + políticas RLS). Se marca COMPLETED.
- Estado: TASK-01 COMPLETED; siguiente TASK-02 (migración base de privilegios),
  `gate: humano`. Puede iniciarse con `/start-task`. El ISSUE de recolección de
  tests sigue pendiente para el Orquestador.

## 2026-12-03 — ISSUE (01-core-tenancy TASK-02)

- Hallazgo (reportado por el Trabajador): el entregable de TASK-02 exige un test
  de privilegios de `sigot_app`, pero sus `allowed_files` solo cubren
  `backend/apps/core/migrations/` y pytest aún no descubre tests fuera de
  `backend/tests/` (el punto ciego que arregla TASK-05). El test no se puede
  crear sin violar la ley 2. Es el segundo bloqueo del mismo tipo en la feature
  (ver ISSUE de TASK-01: entregable que no cabe en `allowed_files`).
- Impacto: bloqueo de cierre de TASK-02; deuda de proceso recurrente al
  escribir tareas.
- Desviación reportada (aprobada): la migración 0002 añade GRANTs explícitos
  retroactivos sobre tablas/secuencias de 0001 (los `ALTER DEFAULT PRIVILEGES`
  no aplican a objetos preexistentes); sin ellos `sigot_app` no tendría acceso.
- **Decisión del Humano (2026-12-03):** (1) TASK-02 queda como migración-only;
  el test de privilegios se TRASLADA a TASK-05, que ya toca `backend/tests/`
  y corrige el descubrimiento de pytest. (2) Se aprueba la desviación de los
  GRANTs retroactivos; `plan.md` queda actualizado con la nota. Mismo patrón
  de resolución que el ISSUE de TASK-01 (consistencia).
- Mejora de proceso candidata (ley 12): al escribir `task.md`, validar que cada
  entregable tipo "test" tenga un `allowed_files` donde pytest realmente lo
  descubra.
- Estado: resuelto por decisión del Humano (2026-12-03); el Orquestador aplicó
  los cambios en `task.md` (supersede de TASK-02, entregable ampliado de
  TASK-05) y `plan.md`. TASK-02 sigue en READY_FOR_REVIEW a la espera de la
  aprobación del Humano (gate humano, DDL/seguridad).

## 2026-12-03 — 01-core-tenancy TASK-02 (Trabajador)

- Entregable: `backend/apps/core/migrations/0002_default_privileges.py` —
  `ALTER DEFAULT PRIVILEGES FOR ROLE sigot_migrate` (TABLES: SELECT/INSERT/
  UPDATE/DELETE; SEQUENCES: USAGE/SELECT) hacia `sigot_app`, más GRANTs
  explícitos retroactivos sobre tablas/secuencias existentes de 0001 (los
  defaults no aplican a objetos preexistentes; aprobado por el Humano). El test
  de privilegios se traslada a TASK-05 (decisión del Humano; ver ISSUE arriba).
- Verify: `scripts/verify.sh` verde (BD+init idempotente, ruff, pytest 1 passed,
  eslint+tsc, build 878.87 kB, deriva 44 deps). Migración aplicada a la BD dev
  (`manage.py migrate` OK); verificación manual: `pg_default_acl` muestra
  `sigot_app=arwd` en TABLES y `rU` en SEQUENCES; tabla nueva creada por
  `sigot_migrate` → CRUD como `sigot_app` OK; tablas existentes sin contexto →
  0 filas (falla cerrada) sin permission denied.
- Archivos: `backend/apps/core/migrations/0002_default_privileges.py`;
  bookkeeping `progress/current-task.json`, `progress/history.md`,
  `spec/features/01-core-tenancy/task.md`.
- Desviaciones: GRANTs retroactivos sobre objetos de 0001 (autorizado por el
  Humano 2026-12-03; registrado en `plan.md`). Gate humano (DDL/seguridad).

## 2026-12-03 — Aprobación del Humano (01-core-tenancy TASK-02)

- **Decisión del Humano (2026-12-03):** aprueba y da por COMPLETED TASK-02
  (migración base de privilegios), con la desviación de los GRANTs retroactivos
  y el test trasladado a TASK-05 ya aprobados.
- Estado: TASK-02 COMPLETED; siguiente TASK-03 (audit_log append-only),
  `gate: humano`. Puede iniciarse con `/start-task`.

## 2026-12-03 — 01-core-tenancy TASK-03 (Trabajador)

- Entregable: modelo `AuditLog` append-only (`db_table=core_audit_log`) con hash
  encadenado `sha256(prev_hash + contenido canónico)`, API interna
  `apps.core.audit.log()` como único punto de escritura (lock por organización +
  `SELECT ... FOR UPDATE` de la última fila para mantener la cadena bajo
  concurrencia), migración `0003_auditlog` con RLS `org_isolation` y `REVOKE
  UPDATE, DELETE ... FROM sigot_app` posterior a los default privileges. Tests:
  cadena de hash íntegra, UPDATE/DELETE denegados como `sigot_app`, y dos
  inserciones concurrentes conservan la cadena.
- Verify: `scripts/verify.sh` verde (BD+init idempotente, ruff, pytest 4 passed
  = smoke + 3 de auditoría, eslint+tsc, build 878.87 kB, deriva 44 deps);
  `makemigrations --check` sin cambios.
- Archivos: `backend/apps/core/models.py`, `backend/apps/core/audit.py`,
  `backend/apps/core/migrations/0003_auditlog.py`,
  `backend/tests/test_audit_log.py`; bookkeeping `progress/current-task.json`,
  `progress/history.md`, `spec/features/01-core-tenancy/task.md`.
- Desviaciones: detalle de robustez — además del lock de la última fila se
  bloquea la fila de la organización para cubrir la carrera cuando aún no hay
  filas (consistente con la mitigación del plan "secuencia por organización +
  lock de fila al insertar"). Sin cambio de contrato ni de seguridad.

## 2026-12-03 — Aprobación del Humano (01-core-tenancy TASK-03)

- **Decisión del Humano (2026-12-03):** aprueba TASK-03 (audit_log append-only)
  con el detalle de robustez del lock por organización. Se marca COMPLETED.
- Estado: TASK-03 COMPLETED; siguiente TASK-04 (contexto de tenant + Manager,
  falla cerrada), `gate: humano`. Puede iniciarse con `/start-task`.

## 2026-12-03 — 01-core-tenancy TASK-04 (Trabajador)

- Entregable: `ATOMIC_REQUESTS = True` en la conexión por defecto; `TenantAPIView`
  (base DRF) que tras autenticar emite `SET LOCAL app.current_org_id` y fija el
  tenant en un thread-local (vista de negocio sin organización → 403; catálogos
  compartidos con `requires_tenant = False`); `OrganizationManager` (defensa en
  profundidad) asignado como manager por defecto de `Organization` y heredado por
  `UserManager`, filtrando por el tenant activo. Tests: request sin contexto →
  cero filas; request autenticado → solo su org; sin auth → 403; manager y
  `_default_manager` (el que usa el Admin) acotados por org.
- Verify: `scripts/verify.sh` verde (BD+init idempotente, ruff, pytest 9 passed =
  smoke + 3 de auditoría + 5 de tenancy, eslint+tsc, build 878.87 kB, deriva 44
  deps); tests de la app aparte 6 passed; `makemigrations --check` sin cambios.
- Archivos: `backend/apps/core/managers.py`, `backend/apps/core/views.py`,
  `backend/apps/core/models.py`, `backend/config/settings/base.py`,
  `backend/tests/test_tenancy.py`; bookkeeping `progress/current-task.json`,
  `progress/history.md`, `spec/features/01-core-tenancy/task.md`.
- Desviaciones: ninguna de producto. Decisión de diseño: cuando no hay tenant en
  el thread-local el manager no añade filtro y delega en RLS (garantía final,
  falla cerrada); cuando hay tenant, además filtra. Se mantiene así para no
  romper el camino de escritura de `audit.log` (TASK-03), que recibe la
  organización explícita. Gate humano (seguridad) → `READY_FOR_REVIEW`.

## 2026-12-03 — Aprobación del Humano (01-core-tenancy TASK-04)

- **Decisión del Humano (2026-12-03):** aprueba TASK-04 (contexto de tenant +
  Manager, falla cerrada) con la decisión de diseño del manager (sin tenant en
  thread-local delega en RLS; con tenant filtra). Se marca COMPLETED.
- Estado: TASK-04 COMPLETED; siguiente TASK-05 (test de aislamiento + paso 6 de
  verify), `gate: humano`. Puede iniciarse con `/start-task`.

## 2026-12-03 — 01-core-tenancy TASK-05 (Trabajador)

- Entregable: `pyproject.toml` con `testpaths = ["backend"]` (pytest ahora
  descubre `backend/apps/*/tests/`, cerrando el ISSUE de TASK-01);
  `backend/tests/test_rls_isolation.py` (CA-01 con `django_db(transaction=True)`
  y conexión como `sigot_app`: org A ve sus filas, org B no ve las de A, sin
  contexto → cero filas, e insert cruzado A→B rechazado por `WITH CHECK`);
  `backend/tests/test_default_privileges.py` (movido de TASK-02: GRANTs
  retroactivos de 0001 y `ALTER DEFAULT PRIVILEGES` sobre tabla nueva creada
  por `sigot_migrate`); paso 6/6 de `scripts/verify.sh` (migra la BD dev y
  exige `org_isolation` + `ENABLE` + `FORCE` RLS en toda tabla con
  `organization_id` y en `core_organization`, vía `pg_policies`/`pg_class`).
- Verify: `scripts/verify.sh` verde — BD+init idempotente; ruff OK; pytest 19
  passed (smoke + auditoría + tenancy + 6 de la app + 2 RLS + 2 privilegios);
  eslint+tsc OK; build OK (878.87 kB); deriva 44 deps; paso 6 "Cobertura RLS: 3
  tablas de negocio con org_isolation + FORCE".
- Archivos: `pyproject.toml`, `scripts/verify.sh`,
  `backend/tests/test_rls_isolation.py`, `backend/tests/test_default_privileges.py`;
  bookkeeping `progress/current-task.json`, `progress/history.md`,
  `spec/features/01-core-tenancy/task.md`.
- Desviaciones: ninguna de producto. Nota de diseño: el paso 6 ejecuta
  `migrate` (rol `sigot_migrate`) dentro de verify para que la comprobación de
  `pg_policies` funcione también con un volumen nuevo/CI; no cambia el contrato
  del plan (query a `pg_policies`). Gate humano (seguridad) →
  `READY_FOR_REVIEW`; no se marca COMPLETED.

## 2026-12-03 — Aprobación del Humano (01-core-tenancy TASK-05)

- **Decisión del Humano (2026-12-03):** aprueba TASK-05 (test de aislamiento
  CA-01 + `testpaths` ampliado + paso 6 de cobertura RLS + test de privilegios
  movido desde TASK-02) con la nota de diseño de migrar la BD dev dentro del
  paso 6. Se marca COMPLETED.
- Estado: TASK-05 COMPLETED; siguiente TASK-06 (auditoría de cierre, Revisor en
  sesión aparte), `gate: humano (cierre de feature)`. Puede iniciarse con
  `/start-task`.

## 2026-12-03 — 01-core-tenancy TASK-06 (Revisor)

- Entregable: auditoría de cierre de solo lectura. Verify completo verde; diff
  acotado (37e4151..HEAD) con todo el código de producto dentro de los
  allowed_files acumulados de la feature; cero deps/config fuera de
  `tech-stack.md`; checklist CA-01…CA-05 cumplido; `makemigrations --check` sin
  drift.
- Verify: `scripts/verify.sh` verde — BD+init idempotente; ruff (28 files);
  pytest 19 passed; eslint+tsc OK; build 878.87 kB; deriva 44 deps sin deriva;
  paso 6 "Cobertura RLS: 3 tablas de negocio con org_isolation + FORCE".
- Archivos: ninguno de producto (auditoría de solo lectura); bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/01-core-tenancy/task.md`.
- Desviaciones: ninguna. Observación no bloqueante: CA-02 se demuestra con
  catálogo compartido (`requires_tenant=False`) para el caso cero filas; el
  camino de vista de negocio sin auth se cubre con 403.
- **Aprobación del Humano (2026-12-03):** aprueba el veredicto VERDE y el cierre
  de la feature. TASK-06 pasa a COMPLETED.

## 2026-12-03 — Cierre de feature 01-core-tenancy (métricas y proceso)

- Métricas (aproximadas, ley 12): tokens ~35–45k (estimado, no instrumentado);
  tiempo ~1 sesión intensa. Subtareas de corrección: 0 en código; 2 ISSUEs de
  planeación resueltos por decisión del Humano (TASK-01: recolección de tests;
  TASK-02: test de privilegios trasladado a TASK-05).
- Mejora de proceso aplicada: **Revisor como sesión aparte** para la auditoría
  de cierre (regla del roadmap); veredicto emitido sin tocar código de producto.
  Medición: auditoría = 1 verify completo verde + diff acotado + checklist
  CA-01…CA-05, sin cambios de producto.
- Estado: **feature 01-core-tenancy CERRADA** (auditoría verde + aprobación del
  Humano). Siguiente: 02-core-auth (el Orquestador puede generar su `plan.md`
  conforme a la ley 11, ya desbloqueada).

## 2026-12-04 — Apertura de 02-core-auth (Orquestador)
- Entregable: plan de 02-core-auth **ratificado por el Humano (2026-12-04)**
  tras cierre verde de 01-core-tenancy (ley 11). spec.md, plan.md y task.md
  ya existían completos y coherentes con la constitución y tech-stack.md:
  sin cambios, sin dependencias nuevas.
- Verify: no aplica (sin cambios de producto; solo punteros).
- Archivos: progress/current-task.json, progress/history.md.
- Desviaciones: ninguna.
- Estado: `current-task.json` apuntado a 02-core-auth TASK-01 (gate humano,
  auth). Lista para `/start-task` en sesión limpia de Trabajador.

## 2026-12-04 — ISSUE (02-core-auth TASK-01)
- Hallazgo: el Trabajador implementó una migración/RLS no descrita en plan.md
  (política `user_auth_lookup` + claim `org_id` en los tokens) **antes** de
  reportarla. El orden correcto era `/log-issue` primero y esperar la decisión
  del Humano. Lo reportó transparentemente al entregar en READY_FOR_REVIEW.
- Impacto: deuda de proceso (no bloquea la tarea; la solución técnica es
  sólida, fail-closed y verify está verde).
- Propuesta: recordatorio de proceso — ante un vacío de spec, `/log-issue`
  antes de implementar. La solución técnica quedó aprobada y asentada con
  fecha en plan.md (2026-12-04, decisión del Humano con **supersede**).
- Estado: **resuelto** — decisión del Humano asentada en plan.md el
  2026-12-04; se cierra con la tarea.

## 2026-12-04 — 02-core-auth TASK-01 (Trabajador)
- Entregable: endpoints `POST /api/v1/auth/login`, `/refresh`, `/logout` y
  `GET /api/v1/auth/me` según contratos del plan; access en body, refresh en
  cookie HttpOnly/Secure/SameSite=Lax `Path=/api/v1/auth`; rotación con
  blacklist en BD (simplejwt 5.5.1, access 15 min / refresh 7 días); tests de
  CA-01 (rotación + reuso→401) y CA-02 (logout revoca server-side).
- Verify: scripts/verify.sh completo en verde — ruff, 26 pytest, eslint+tsc,
  build, 44 deps sin deriva, RLS 3 tablas con org_isolation + FORCE.
- Archivos: backend/config/settings/base.py, backend/config/urls.py,
  backend/apps/core/{auth_views,authentication,urls,managers,views}.py,
  backend/apps/core/migrations/0004_user_auth_lookup_policy.py,
  backend/tests/test_auth.py. Todos ⊆ allowed_files.
- Desviaciones: política RLS `user_auth_lookup` + claim `org_id` no descritos
  en plan.md original → **autorizados por el Humano el 2026-12-04** y
  asentados en plan.md con **supersede**; ISSUE de proceso registrado y
  resuelto en la entrada anterior.

## 2026-12-04 — 02-core-auth TASK-02 (Trabajador)
- Entregable: modelo `Invitation` (token SHA-256, un solo uso, 72 h; `role`,
  `expires_at`, `used_at`, `created_by`), comando `create_invitation`
  (`--org --email --role`, resuelve la org bajo RLS e imprime el token una
  sola vez) y `POST /api/v1/auth/register` que valida hash/caducidad/uso único
  y crea el usuario activo en la org de la invitación; tests de CA-04.
- Verify: scripts/verify.sh completo en verde — ruff, 31 pytest, eslint+tsc,
  build, 44 deps sin deriva, RLS 4 tablas con org_isolation + FORCE.
- Archivos: backend/apps/core/{models,invitations,auth_views,urls}.py,
  backend/apps/core/management/commands/create_invitation.py,
  backend/apps/core/migrations/0005_invitation.py,
  backend/tests/test_invitations.py. Todos ⊆ allowed_files.
- Desviaciones: política RLS `invitation_org_lookup` (lookup acotado por slug,
  fail-closed vía `app.invitation_org_slug`) no descrita en plan.md original →
  **autorizada por el Humano el 2026-12-04**. `invitation_token_lookup` sigue
  el patrón ya aprobado de `user_auth_lookup`.
- **Aprobación del Humano (2026-12-04):** aprueba TASK-02 y la política
  `invitation_org_lookup`. TASK-02 pasa a COMPLETED. Siguiente: TASK-03
  (gate humano).

## 2026-12-04 — 02-core-auth TASK-03 (Trabajador)
- Entregable: permisos base `IsAdmin`/`IsEditor`/`IsViewer` en
  `core/permissions.py` (visor = solo lectura vía `SAFE_METHODS`, CA-03); el
  login escribe cada intento (éxito/fallo) en `audit_log` con usuario, IP,
  user-agent y resultado (CA-05).
- Verify: `scripts/verify.sh` completo en verde — ruff, 49 pytest (incluye
  tests de CA-03 y CA-05), eslint+tsc, build, 44 deps sin deriva, RLS 4 tablas
  con org_isolation + FORCE.
- Archivos: backend/apps/core/permissions.py,
  backend/apps/core/auth_views.py, backend/tests/test_permissions.py,
  backend/tests/test_auth.py. Todos ⊆ allowed_files.
- Desviaciones: un login con email desconocido no se audita porque no existe
  organización a la que atribuir la fila (`audit_log` es por tenant y RLS
  falla cerrado); los fallos con email existente sí se auditan. Pendiente de
  aprobación del Humano (gate humano). Siguiente: TASK-04 (gate auto).

## 2026-12-04 — Decisión del Humano sobre desviación de TASK-03 (Orquestador)
- Decisión: el Humano **acepta la desviación** (Opción A): no se auditan
  logins con email desconocido; auditarlo exigiría relajar el aislamiento
  RLS de `audit_log`, lo cual se rechaza.
- Acción del Orquestador: CA-05 de `spec/features/02-core-auth/spec.md`
  actualizado con matiz fechado y marca **supersede** (2026-12-04).
- Estado: TASK-03 queda con visto bueno del Humano; el checkbox de COMPLETED
  y el avance de `current-task.json` los ejecuta el Trabajador vía
  `/close-task` (no el Orquestador). Siguiente: TASK-04 (gate auto).

## 2026-12-04 — 02-core-auth TASK-04 (Trabajador)
- Entregable: página de login (MUI) y de registro por invitación
  (`/register?token=`), `authProvider` de Refine (login/logout/check/
  getIdentity/register) con access token en `localStorage` y header Bearer,
  cookie de refresh manejada con `withCredentials`, y guard de rutas con
  `Authenticated` protegiendo `/health`. El proxy de Vite a `/api` ya existía.
- Verify: `scripts/verify.sh` completo en verde — ruff, 49 pytest, eslint+tsc,
  build, 44 deps sin deriva, RLS 4 tablas con org_isolation + FORCE.
- Archivos: frontend/src/App.tsx, frontend/src/lib/api.ts,
  frontend/src/lib/tokenStore.ts, frontend/src/authProvider.ts,
  frontend/src/pages/Login.tsx, frontend/src/pages/Register.tsx.
  Todos ⊆ allowed_files.
- Desviaciones: ninguna.
- **Aprobación del Humano (2026-12-04):** gate auto aprobado; TASK-04 pasa a
  COMPLETED. Siguiente: TASK-05 (auditoría de cierre, gate humano).

## 2026-12-04 — 02-core-auth TASK-05 (Revisor, solo lectura)

- Entregable: auditoría de cierre de la feature. Verify completo en verde:
  BD+init idempotente, ruff (41 archivos), 49 pytest, eslint+tsc, build
  (944.73 kB), 44 deps sin deriva, RLS en 4 tablas con org_isolation + FORCE.
- Diff acotado (`5369e74..HEAD`): 24 archivos de producto, todos ⊆ allowed_files
  acumulados (`backend/apps/core/`, `backend/config/`, `backend/tests/`,
  `frontend/src/`); sin cambios en infra, `.env`, lockfiles ni manifiestos de
  deps. Bookkeeping en `spec/` y `progress/` es del Orquestador.
- Checklist: CA-01 OK (login access+cookie HttpOnly/Secure/Lax, rotación con
  blacklist, reuso→401); CA-02 OK (logout revoca server-side, replay→401);
  CA-03 OK (IsViewer = SAFE_METHODS, visor→403 en POST/PUT/PATCH/DELETE);
  CA-04 OK (token SHA-256, TTL 72 h, un solo uso, usado/expirado→400);
  CA-05 OK (éxito y fallo en `audit_log`; email desconocido no audita por RLS,
  matiz **supersede** aprobado 2026-12-04).
- **Veredicto: VERDE.** Observaciones no bloqueantes: warning de chunk >500 kB
  en build; `except A, B:` sin paréntesis (PEP 758, válido en Python 3.14
  pineado).
- **Aprobación del Humano (2026-12-04):** aprueba el veredicto; TASK-05 pasa a
  COMPLETED.

## 2026-12-04 — Cierre de feature 02-core-auth (métricas y proceso)

- Métricas (aproximadas, ley 12): tokens ~40–50k (estimado, no instrumentado);
  tiempo ~1 sesión intensa. Subtareas de corrección: 0 en código; 2 desviaciones
  de planeación resueltas por decisión del Humano (TASK-01: política
  `user_auth_lookup` + claim `org_id`; TASK-02: políticas de lookup de
  invitación; ambas con **supersede** en `plan.md`) y 1 matiz de CA-05
  (auditoría de email desconocido).
- Mejora de proceso aplicada: auditoría de cierre en sesión aparte (Revisor solo
  lectura) confirmando diff acotado a allowed_files acumulados, cero
  deps/config no autorizados y checklist CA-01…CA-05; sin cambios de producto.
- Estado: **feature 02-core-auth CERRADA** (auditoría verde + aprobación del
  Humano 2026-12-04). Siguiente: 03-core-soporte (`plan.md` ya existe; el
  Orquestador puede ratificarlo conforme a la ley 11, ya desbloqueada).

## 2026-12-04 — 03-core-soporte TASK-01 (Trabajador)

- Entregable: `EncryptedTextField` (MultiFernet, prefijo `enc:v1:`,
  descifra al leer) + `mask_value` (`**************1234`); endpoint
  `POST /api/v1/reveal` que resuelve la entidad por `app_label.Modelo`, solo
  revela campos `EncryptedTextField` de modelos tenant-scoped, filtra por la
  org del usuario además de RLS, exige rol admin/editor y registra cada
  revelado en `audit_log`; `FERNET_KEYS` leída desde entorno.
- Verify: `scripts/verify.sh` completo en verde — ruff (45 archivos),
  54 pytest, eslint+tsc, build (944.73 kB), 44 deps sin deriva, RLS en
  4 tablas con org_isolation + FORCE.
- Archivos: .env.example, backend/apps/core/fields.py,
  backend/apps/core/reveal.py, backend/apps/core/reveal_views.py,
  backend/apps/core/permissions.py, backend/config/settings/base.py,
  backend/config/urls.py, backend/tests/test_encryption.py. Todos ⊆
  allowed_files.
- Desviaciones (ratificadas por el Humano 2026-12-04): `EncryptedTextField`
  se implementó sobre `TextField` y no sobre `CharField` como decía
  `plan.md`, porque el token Fernet crece y `CharField` puede truncar; el
  revelado usa resolución dinámica por `app_label.Modelo` para que las
  features siguientes lo consuman sin modificar `core`.
- **Aprobación del Humano (2026-12-04):** aprueba TASK-01; pasa a COMPLETED.
  Gate humano respetado: no se inicia TASK-02. Siguiente: TASK-02
  (StoredFile + storage local + URL firmada, gate humano), pendiente de
  `/start-task`.

## 2026-12-04 — 03-core-soporte TASK-02 (Trabajador)

- Entregable: modelo `StoredFile` con RLS `org_isolation` (ENABLE + FORCE);
  interfaz `FileStorage` + `LocalFileStorage` (raíz desde `FILES_STORAGE_ROOT`,
  fuera de STATIC/MEDIA); subida `POST /api/v1/files` con validación
  PDF/JPG/PNG ≤ 5 MB y recompresión Pillow (≤ 1920 px, calidad 80); descarga
  `GET /api/v1/files/{id}/download?exp=&sig=` con HMAC-SHA256 de
  `file_id:org_id:exp`, TTL ≤ 5 min y doble control de org (firma + lookup
  tenant acotado por RLS).
- Verify: `scripts/verify.sh` verde — BD+init idempotente; ruff (53 archivos);
  pytest 62 passed (8 nuevos de CA-02); eslint+tsc; build (944.73 kB); 44 deps
  sin deriva; RLS en 5 tablas con org_isolation + FORCE. `makemigrations
  --check` → sin cambios.
- Archivos: backend/apps/core/models.py, backend/apps/core/files/
  (__init__, base, local, signing, uploads, views),
  backend/apps/core/migrations/0006_storedfile.py,
  backend/config/settings/base.py, backend/config/urls.py,
  backend/tests/test_files.py. Todos ⊆ allowed_files. Bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/03-core-soporte/task.md`.
- Desviaciones: ninguna. Gate humano (seguridad) → `READY_FOR_REVIEW`; no se
  marca COMPLETED. Pendiente de aprobación explícita del Humano.

## 2026-12-04 — Aprobación del Humano (03-core-soporte TASK-02)

- **Decisión del Humano (2026-12-04):** aprueba TASK-02 (StoredFile + storage
  local + URL firmada). Se marca COMPLETED.
- Estado: TASK-02 COMPLETED; siguiente TASK-03 (catálogos compartidos +
  semillas), `gate: auto`. `current-task.json` queda en IDLE (arranque en frío);
  puede iniciarse con `/start-task`.

## 2026-12-04 — Corrección del Orquestador (03-core-soporte TASK-03)

- **Hallazgo del Trabajador (2026-12-04):** `allowed_files` de TASK-03
  (`["backend/apps/catalogos/", "backend/tests/"]`) omitía `backend/config/`;
  sin tocar `settings/base.py` (INSTALLED_APPS) ni `urls.py` (rutas) la app
  `catalogos` no puede cargarse ni servir endpoints. Mismo tipo de bloqueo
  ya resuelto en TASK-01 y TASK-02, que sí incluyen `backend/config/`.
- **Corrección del Orquestador (2026-12-04):** se amplía `allowed_files` de
  TASK-03 a `["backend/apps/catalogos/", "backend/config/", "backend/tests/"]`
  en `spec/features/03-core-soporte/task.md` (marcado como **supersede**) y en
  `progress/current-task.json`. Gate se mantiene `auto` (registro de app +
  rutas de solo lectura, consistente con el patrón de la feature). La tarea
  sigue `IN_PROGRESS`; el Trabajador puede reanudar con `/start-task`.

## 2026-12-04 — 03-core-soporte TASK-03 (Trabajador)

- Entregable: app `catalogos` con modelos `Banco` (clave SPEI, nombre, activo),
  `GeoEstado`, `GeoMunicipio` y `GeoLocalidad` (CVEGEO INE, PK natural, sin
  `organization_id` ni RLS); migración `0001_initial` que, tras la de
  privilegios base, deja a `sigot_app` solo `SELECT` (REVOKE de escritura);
  comando idempotente `seed_catalogos` (20 bancos SPEI, Yucatán con sus 106
  municipios y la cabecera municipal como localidad `0001`); viewsets de solo
  lectura (`/api/v1/catalogos/{bancos,estados,municipios,localidades}/`, con
  filtros `?estado=` y `?municipio=`) registrados en `INSTALLED_APPS` y
  `config/urls.py`; tests de CA-03.
- Verify: `scripts/verify.sh` verde — BD+init idempotente; ruff (65 archivos);
  pytest 68 passed (6 nuevos de CA-03); eslint+tsc; build (944.73 kB); 44 deps
  sin deriva; RLS en 5 tablas con org_isolation + FORCE.
- Archivos: `backend/apps/catalogos/` (`__init__`, `apps`, `models`,
  `serializers`, `views`, `urls`, `migrations/0001_initial`,
  `management/commands/seed_catalogos`, `data/{bancos,geo_estados,
  geo_municipios}.csv`), `backend/config/settings/base.py`,
  `backend/config/urls.py`, `backend/tests/test_catalogos.py`; bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/03-core-soporte/task.md`. Todos ⊆ allowed_files ampliados.
- Desviaciones: la migración declara dependencia explícita de
  `core.0002_default_privileges` para que el `GRANT ... ON ALL TABLES` de esa
  migración no re-otorgue escritura a `sigot_app` después del REVOKE (detectado
  por el test de privilegios). El comando de semillas, por el diseño de solo
  lectura de los catálogos, debe ejecutarse con el rol de migración
  (`DATABASE_URL="$DATABASE_URL_MIGRATE"`), documentado en su ayuda. Gate
  `auto` → COMPLETED; siguiente TASK-04 (genéricos).

## 2026-12-04 — 03-core-soporte TASK-04 (Trabajador)

- Entregable: app `genericos` con modelos `Telefono`, `Correo` y `RedSocial`
  ligados a un dueño polimórfico (`content_type` + `object_id`), org-scoped con
  RLS; constraint parcial de un solo `principal=True` por (dueño, tipo); y
  serializers/viewsets genéricos reutilizables. Registro en `INSTALLED_APPS` y
  router montado en `/api/v1/genericos/`.
- Verify: `scripts/verify.sh` verde — BD+init idempotente; ruff (74 archivos);
  pytest 72 passed (4 nuevos de CA-04); eslint+tsc; build (944.73 kB); 44 deps
  sin deriva; RLS en 8 tablas con org_isolation + FORCE (3 nuevas).
- Archivos: `backend/apps/genericos/` (`__init__`, `apps`, `models`,
  `serializers`, `views`, `urls`, `migrations/0001_initial`),
  `backend/config/settings/base.py`, `backend/config/urls.py`,
  `backend/tests/test_genericos.py`; bookkeeping `progress/current-task.json`,
  `progress/history.md`, `spec/features/03-core-soporte/task.md`. Todos ⊆
  allowed_files.
- Desviaciones: ninguna. Nota de implementación: `Meta.validators = []` en los
  serializers para desactivar el `UniqueTogetherValidator` automático de DRF,
  que ignora la condición del constraint parcial y bloqueaba indebidamente
  segundos contactos no principales; la regla se valida en el serializer y el
  constraint SQL queda como última defensa. Gate `auto` → COMPLETED; siguiente
  TASK-05 (auditoría de cierre).

## 2026-12-04 — 03-core-soporte TASK-05 (Revisor, solo lectura)

- Entregable: auditoría de cierre de la feature. Verify completo en verde:
  BD+init idempotente; ruff (74 archivos); 72 pytest; eslint+tsc; build
  (944.73 kB); 44 deps sin deriva; RLS en 8 tablas con org_isolation + FORCE.
  `makemigrations --check --dry-run` → "No changes detected".
- Diff acotado (`7a5c31f..HEAD`): todo el código de producto cae en los
  `allowed_files` acumulados (`backend/apps/{core,catalogos,genericos}/`,
  `backend/config/`, `backend/tests/`, `.env.example`); sin cambios en infra,
  lockfiles, `pyproject.toml`, `package.json`, `scripts/` ni CI. Fuera de
  producto solo bookkeeping (`progress/`, `spec/features/03-core-soporte/task.md`).
- Checklist: CA-01 OK (cifrado en reposo verificable por SQL, máscara
  `**************1234`, revelado admin/editor auditado en `audit_log`);
  CA-02 OK (subida + descarga firmada HMAC, expirada→410, firma falsa/otra
  org→403, archivo de otra org inaccesible, Pillow recomprime); CA-03 OK
  (bancos y geo Yucatán legibles sin tenant, solo lectura vía API, `sigot_app`
  con SELECT únicamente); CA-04 OK (teléfono/correo/red con dueño polimórfico,
  un solo `principal` por constraint parcial, RLS aísla orgs); CA-05 OK (paso 6
  de verify: 8 tablas con org_isolation + FORCE).
- **Veredicto: VERDE.** Observación no bloqueante: warning de chunk >500 kB en
  build (heredado, ya anotado en features previas).
- Gate humano (cierre de feature): `READY_FOR_REVIEW`, pendiente de aprobación
  explícita del Humano. No se marca COMPLETED ni se cierra la feature.

## 2026-12-04 — Aprobación del Humano (03-core-soporte TASK-05)

- **Decisión del Humano (2026-12-04):** aprueba el veredicto VERDE y el cierre
  de la feature 03-core-soporte. TASK-05 pasa a COMPLETED.

## 2026-12-04 — Cierre de feature 03-core-soporte (métricas y proceso)

- Métricas (aproximadas, ley 12): tokens ~35–45k (estimado, no instrumentado);
  tiempo ~1 sesión intensa. Subtareas de corrección: 0 en código; 1 ISSUE de
  planeación resuelto por el Orquestador (TASK-03: `allowed_files` omitía
  `backend/config/`, ampliado con **supersede**); desviaciones de producto
  ratificadas por el Humano (TASK-01: `EncryptedTextField` sobre `TextField`;
  TASK-03: dependencia explícita de `core.0002_default_privileges` en la
  migración de catálogos).
- Mejora de proceso aplicada: auditoría de cierre en sesión aparte (Revisor solo
  lectura) confirmando verify completo en verde, diff acotado a los
  `allowed_files` acumulados, cero deps/config no autorizados y checklist
  CA-01…CA-05; sin cambios de producto. Re-verify completo al aprobar el Humano.
- Estado: **feature 03-core-soporte CERRADA** (auditoría verde + aprobación del
  Humano 2026-12-04). Siguiente: 04-prensa-directorio (el Orquestador puede
  ratificar su `plan.md` conforme a la ley 11, ya desbloqueada).

## 2026-12-04 — Apertura de 04-prensa-directorio (Orquestador)

- Entregable: `current-task.json` apuntado a 04-prensa-directorio TASK-01
  (Modelos del directorio + catálogos propios), `estado: TODO`,
  `allowed_files: ["backend/apps/prensa/", "backend/tests/"]`.
- Verify: no aplica (sin cambios de producto; solo punteros).
- Archivos: progress/current-task.json, progress/history.md.
- Desviaciones: ninguna.
- Estado: lista para `/start-task` en sesión limpia de Trabajador. Gate humano
  (migraciones/DDL).

## 2026-12-04 — ISSUE (04-prensa-directorio TASK-01)

- **Hallazgo del Trabajador (2026-12-04):** `allowed_files` de TASK-01
  (`["backend/apps/prensa/", "backend/tests/"]`) omitía `backend/config/`;
  sin registrar `apps.prensa` en `INSTALLED_APPS` (`settings/base.py`) Django
  no descubre modelos/migraciones y no puede correr pytest ni el paso 6 de
  verify. Mismo patrón del ISSUE de 03-core-soporte TASK-03.
- **Corrección del Orquestador (2026-12-04), autorizada por el Humano:** se
  amplía `allowed_files` de TASK-01 a `["backend/apps/prensa/",
  "backend/tests/", "backend/config/"]` en
  `spec/features/04-prensa-directorio/task.md` (marcado como **supersede**) y
  en `progress/current-task.json`. El gate se mantiene `humano`
  (migraciones/DDL). La tarea sigue `IN_PROGRESS`; el Trabajador puede
  reanudar.
- **Mejora de proceso propuesta (anotar al cierre de la feature):** al
  escribir tareas de tipo "crear nueva app Django", el checklist del
  Orquestador debe incluir siempre `backend/config/` en `allowed_files`
  (segundo ISSUE idéntico: 03-core-soporte TASK-03 y este).

## 2026-12-04 — 04-prensa-directorio TASK-01 (Trabajador)

- Entregable: app `prensa` con `Medio`, `FolioSeq` (correlativo con
  `SELECT ... FOR UPDATE`), `HistorialPostura` (append-only), `Contacto`,
  `CuentaBancaria` (CLABE/tarjeta con `EncryptedTextField` y `clabe_last4`) y
  catálogos propios `TipoMedio` (5 valores por defecto precargables) y
  `Rubro`; migración `0001_initial` con `org_isolation` (ENABLE + FORCE) en
  las 7 tablas y REVOKE de UPDATE/DELETE sobre `prensa_historialpostura`;
  tests de folio único por org, correlativo independiente por org e historial
  append-only.
- Verify: `scripts/verify.sh` verde — BD+init idempotente; ruff (80
  archivos); pytest 76 passed (4 nuevos); eslint+tsc; build (944.73 kB); 44
  deps sin deriva; paso 6 "Cobertura RLS: 15 tablas de negocio con
  org_isolation + FORCE". `makemigrations --check` → "No changes detected".
- Archivos: `backend/apps/prensa/` (`__init__`, `apps`, `models`,
  `migrations/0001_initial`), `backend/tests/test_prensa_models.py`,
  `backend/config/settings/base.py` (INSTALLED_APPS). Todos ⊆ allowed_files
  ampliados. Bookkeeping: `progress/current-task.json`, `progress/history.md`,
  `spec/features/04-prensa-directorio/task.md`.
- Desviaciones: ninguna autorizada. Nota de implementación: `HistorialPostura`,
  `Contacto` y `CuentaBancaria` llevan `organization` explícita (además del FK
  a `Medio`) para que el paso 6 de verify les exija `org_isolation`, siguiendo
  el patrón de `apps.genericos`; `rubro` se dejó nullable y `dia_pago` con
  validadores 1–31 según el plan. Gate humano (migraciones/DDL) →
  `READY_FOR_REVIEW`; no se marca COMPLETED.

## 2026-12-04 — Aprobación del Humano (04-prensa-directorio TASK-01)

- **Decisión del Humano (2026-12-04):** aprueba TASK-01 (modelos del
  directorio + catálogos propios, RLS y REVOKE de historial). Se marca
  COMPLETED.
- Verify: re-verify completo en verde al aprobar (`scripts/verify.sh`) — ruff,
  76 pytest, eslint+tsc, build (944.73 kB), 44 deps sin deriva, RLS en 15
  tablas con org_isolation + FORCE.
- Estado: TASK-01 COMPLETED; siguiente TASK-02 (API del directorio + validación
  CLABE), `gate: humano`. `current-task.json` queda en IDLE (arranque en frío);
  puede iniciarse con `/start-task`.

## 2026-12-04 — ISSUE (04-prensa-directorio TASK-02)

- **Hallazgo del Trabajador (2026-12-04):** `allowed_files` de TASK-02
  (`["backend/apps/prensa/", "backend/tests/"]`) omitía `backend/config/`;
  sin montar `/api/v1/prensa/` en `config/urls.py` los endpoints no existen
  fuera de tests. Mismo patrón recurrente: 03-core-soporte TASK-03,
  04-prensa-directorio TASK-01 y ahora TASK-02.
- **Corrección del Orquestador (2026-12-04), autorizada por el Humano:** se
  amplía `allowed_files` de TASK-02 a `["backend/apps/prensa/",
  "backend/tests/", "backend/config/"]` en
  `spec/features/04-prensa-directorio/task.md` (marcado como **supersede**) y
  en `progress/current-task.json`. Se aplica la misma corrección preventiva a
  TASK-03 (hereda el patrón de acciones sobre la API). El gate se mantiene
  `humano` (lógica de negocio). La tarea sigue `IN_PROGRESS`; el Trabajador
  puede reanudar con `/start-task`.
- **Mejora de proceso (tercera ocurrencia, candidata firme para ley 12):** al
  escribir cualquier tarea cuyo entregable sea API/endpoints de una app, el
  checklist del Orquestador debe incluir `backend/config/` en `allowed_files`
  por defecto (montaje de rutas), no solo al crear la app.

## 2026-12-04 — 04-prensa-directorio TASK-02 (Trabajador)

- Entregable: API `/api/v1/prensa/` con viewsets/serializers de medios,
  `TipoMedio` y `Rubro`; filtros (folio, nombre, tipo, rubro, estatus, postura,
  responsable, municipio, archivado) y paginación estándar; folio asignado en
  create con `FolioSeq` bloqueado por org; acción `postura` que anexa a
  `HistorialPostura` (rechaza repetir la misma) y consulta
  `historial-postura`; cuentas anidadas `medios/{id}/cuentas/` con CLABE de 18
  dígitos validada por dígito verificador, tarjeta opcional, valores
  enmascarados por defecto (`clabe_enmascarada`, `tarjeta_enmascarada`) y
  revelado por el endpoint auditado de feature 03.
- Verify: `scripts/verify.sh` verde — ruff (86 archivos); pytest 80 passed (4
  nuevos de CA-01/CA-02/CA-03); eslint+tsc; build (944.73 kB); 44 deps sin
  deriva; paso 6 "Cobertura RLS: 15 tablas de negocio con org_isolation +
  FORCE".
- Archivos: `backend/apps/prensa/` (`validators`, `serializers`, `filters`,
  `views`, `urls`), `backend/config/urls.py`,
  `backend/tests/test_prensa_api.py`; bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/04-prensa-directorio/task.md`. Todos ⊆ allowed_files
  ampliados (`backend/apps/prensa/`, `backend/tests/`, `backend/config/`).
- Desviaciones: ninguna. Nota de implementación: `DELETE /medios/{id}` responde
  405 hasta TASK-03 (eliminar definitivo exige archivado + folio); se añaden
  endpoints CRUD de los catálogos propios para alimentar los filtros del
  frontend. Gate humano (lógica de negocio) → `READY_FOR_REVIEW`; no se marca
  COMPLETED hasta aprobación.

## 2026-12-04 — Aprobación del Humano (04-prensa-directorio TASK-02)

- **Decisión del Humano (2026-12-04):** aprueba TASK-02 (API del directorio +
  validación CLABE). Se marca COMPLETED.
- Verify: re-verify completo en verde al aprobar (`scripts/verify.sh`) — ruff,
  80 pytest, eslint+tsc, build (944.73 kB), 44 deps sin deriva, RLS en 15
  tablas con org_isolation + FORCE.
- Estado: TASK-02 COMPLETED; siguiente TASK-03 (archivar, eliminar y
  reasignar), `gate: humano`. `current-task.json` queda en IDLE (arranque en
  frío); puede iniciarse con `/start-task`.

## 2026-12-04 — 04-prensa-directorio TASK-03 (Trabajador)

- Entregable: acciones de archivar (`POST medios/{id}/archivar`),
  desarchivar (reversible), archivar en bloque
  (`POST medios/archivar-multiple`, `ids`, máx 20, transaccional) y eliminar
  definitivo (`DELETE medios/{id}`: solo Admin, exige archivado previo +
  `folio_confirmacion`, cascada a contactos/cuentas y registra `audit_log`
  `eliminar`). Reasignación en bloque
  (`POST /api/v1/prensa/reasignar-responsable`, solo Admin, una transacción)
  y servicio `prensa.services.tiene_obligaciones_abiertas(medio) -> False`
  con interfaz estable para 05; archivar/eliminar quedan bloqueados si hay
  obligaciones.
- Verify: `scripts/verify.sh` verde — ruff (88 archivos); pytest 88 passed
  (+8 nuevos de CA-04/CA-05/CA-06); eslint+tsc; build (944.73 kB); 44 deps
  sin deriva; paso 6 "Cobertura RLS: 15 tablas de negocio con org_isolation +
  FORCE".
- Archivos: `backend/apps/prensa/services.py` (nuevo),
  `backend/apps/prensa/views.py`, `backend/apps/prensa/urls.py`,
  `backend/tests/test_prensa_acciones.py` (nuevo); bookkeeping
  `progress/current-task.json`, `progress/history.md`,
  `spec/features/04-prensa-directorio/task.md`. Todos ⊆ allowed_files
  (`backend/apps/prensa/`, `backend/tests/`, `backend/config/`).
- Desviaciones: ninguna. Nota: `HistorialPostura` conserva su protección
  append-only; la cascada de borrado la ejecuta el trigger de integridad y no
  requiere el privilegio revocado a `sigot_app`.

## 2026-12-04 — Aprobación del Humano (04-prensa-directorio TASK-03)

- **Decisión del Humano (2026-12-04):** aprueba TASK-03 (archivar, eliminar y
  reasignar). Se marca COMPLETED.
- Verify: re-verify completo en verde al aprobar (`scripts/verify.sh`) — ruff,
  88 pytest, eslint+tsc, build (944.73 kB), 44 deps sin deriva, RLS en 15
  tablas con org_isolation + FORCE.
- Estado: TASK-03 COMPLETED; siguiente TASK-04 (frontend Refine del
  directorio), `gate: auto`. `current-task.json` queda en IDLE (arranque en
  frío); puede iniciarse con `/start-task`.

## 2026-12-04 — ISSUE (04-prensa-directorio TASK-04)

- **Hallazgo (reportado por el Trabajador en su entrega, 2026-12-04):** el
  `plan.md` §Frontend exige "show con tabs (datos, contactos, cuentas,
  historial de postura)", pero la sección §API nunca definió endpoint de
  contactos y ninguna tarea TASK-01…06 lo tenía en su entregable. La tab
  Contactos de `MedioShow` quedó con un aviso ("el backend aún no expone los
  contactos") porque el Trabajador no podía tocar backend
  (`allowed_files: ["frontend/src/"]`) — actuación correcta: reportó el vacío
  en lugar de improvisar fuera de sus allowed_files.
- **Causa raíz:** vacío de planeación del Orquestador entre TASK-02 (API, sin
  contactos en su entregable) y TASK-04 (frontend, con tab de contactos).
  Cuarta ocurrencia del patrón "entregable que no cabe en lo planeado".
- **Decisión del Humano (2026-12-04):** resolver con una nueva **TASK-04B —
  API y UI de contactos del medio** (gate humano), insertada antes de TASK-05.
  El Orquestador actualizó `task.md` (inserción con **supersede**), `plan.md`
  §API (endpoint `medios/{id}/contactos/` con **supersede** fechado) y
  reapuntó `current-task.json` a TASK-04B.
- **Nota operativa:** el puntero quedó en TASK-05 tras el `/close-task` de
  TASK-04 porque el avance automático de `gate: auto` copió la primera tarea
  en `TODO` del `task.md` en ese momento (TASK-04B aún no existía). Comportamiento
  correcto del arnés; se corrigió reapuntando el puntero al insertar la tarea.
- **Mejora de proceso (ley 12, candidata firme):** al redactar/ratificar un
  `plan.md`, aplicar checklist cruzado frontend↔backend: cada elemento de UI
  del §Frontend (tabs, listados, diálogos) debe tener su endpoint
  correspondiente explícito en §API, y cada tarea debe poder entregar lo que
  promete dentro de sus `allowed_files`.
- Estado: TASK-04B en `TODO`, lista para `/start-task` en sesión limpia de
  Trabajador. Gate humano (lógica de negocio / API).

## 2026-12-04 — 04-prensa-directorio TASK-04 (Trabajador)

- Entregable: recurso Refine `prensa/medios` — lista con DataGrid y filtros
  (folio, nombre, tipo, rubro, estatus, postura, municipio, activos/archivados),
  create/edit con react-hook-form, show con tabs (datos, contactos, cuentas,
  historial de postura), archivar/desarchivar individual y en bloque (≤20),
  eliminación definitiva con confirmación por folio (solo Admin) y componente
  de revelado de CLABE/tarjeta (auto-oculta 10 s + copiar); responsivo móvil.
- Verify: `scripts/verify.sh` verde — ruff (88 archivos); pytest 88 passed;
  eslint+tsc OK; build OK (1.53 MB); 44 deps sin deriva; RLS en 15 tablas con
  org_isolation + FORCE. No bloqueante: warning de chunk >500 kB y aviso de
  React Compiler por `react-hook-form`.
- Archivos: frontend/src/App.tsx, frontend/src/authProvider.ts,
  frontend/src/dataProvider.ts, frontend/src/dataProvider.test.ts,
  frontend/src/lib/prensa.ts, frontend/src/components/MedioForm.tsx,
  frontend/src/components/RevealField.tsx,
  frontend/src/pages/medios/{MedioList,MedioCreate,MedioEdit,MedioShow}.tsx.
  Todos ⊆ allowed_files (`frontend/src/`). Bookkeeping:
  progress/current-task.json, progress/history.md,
  spec/features/04-prensa-directorio/task.md.
- Desviaciones: ninguna de producto. Nota: la pestaña Contactos muestra un
  aviso porque el backend aún no expone endpoint de contactos del medio; se
  habilitará cuando el API los publique. `dataProvider` se adaptó a DRF
  (page/page_size, filtros planos y trailing slash) para que la lista funcione
  contra los viewsets. Gate `auto` → COMPLETED; siguiente TASK-05 (seed).

## 2026-12-04 — 04-prensa-directorio TASK-04B (Trabajador)

- Entregable: endpoints anidados `medios/{id}/contactos/` (CRUD; un solo
  `principal` por medio vía constraint parcial `prensa_contacto_principal_uniq`)
  con los canales teléfonos/correos/redes del contacto gestionados vía app
  `genericos` (expuestos anidados de solo lectura). Limpieza de canales al
  eliminar contacto y al eliminación definitiva del medio (sin FK polimórfica).
  Tests de API y tab Contactos de `MedioShow` consumiendo el endpoint (reemplaza
  el aviso), responsivo móvil.
- Verify: `scripts/verify.sh` verde — ruff check+format OK; pytest 92 passed;
  eslint+tsc OK; build OK (1.53 MB); 44 deps sin deriva; RLS en 15 tablas con
  org_isolation + FORCE. Avisos no bloqueantes preexistentes: chunk >500 kB y
  warning de React Compiler por `react-hook-form`.
- Archivos: backend/apps/prensa/serializers.py,
  backend/apps/prensa/services.py, backend/apps/prensa/views.py,
  backend/tests/test_prensa_contactos.py, frontend/src/lib/prensa.ts,
  frontend/src/pages/medios/MedioShow.tsx. Todos ⊆ allowed_files. Bookkeeping:
  progress/current-task.json, progress/history.md,
  spec/features/04-prensa-directorio/task.md.
- Desviaciones: ninguna de producto. Los canales genéricos no tienen FK a
  `prensa.Contacto` (relación polimórfica por `content_type`/`object_id`), por
  lo que la eliminación los limpia explícitamente con
  `services.eliminar_canales_contacto`/`eliminar_canales_medio` para no dejar
  huérfanos; queda dentro del alcance del entregable. Gate humano aprobado por
  el Humano 2026-12-04 → COMPLETED.

## 2026-12-04 — 04-prensa-directorio TASK-05 (Trabajador)

- Entregable: comando `seed_prensa_demo --org <slug> [--responsable <email>]`,
  idempotente por nombre, que crea 126 medios ficticios con variedad de tipos,
  rubros, estatus, posturas, recurrencias, montos y municipios de Yucatán; si no
  hay catálogos cargados invoca `seed_catalogos`; documentado como solo
  DEV/staging (misión, principio 4). Test de CA-08 (variedad + idempotencia).
- Verify: `scripts/verify.sh` verde — ruff check+format (94 archivos); pytest 93
  passed; eslint+tsc OK; build OK (1.53 MB); 44 deps sin deriva; RLS en 15
  tablas con org_isolation + FORCE. Avisos no bloqueantes preexistentes: chunk
  >500 kB y warning de React Compiler por `react-hook-form`.
- Archivos: backend/apps/prensa/management/ (commands/seed_prensa_demo.py,
  tests/test_seed_prensa_demo.py y `__init__.py` de paquetes). Todos ⊆
  allowed_files. Bookkeeping: progress/current-task.json, progress/history.md,
  spec/features/04-prensa-directorio/task.md.
- Desviaciones: ninguna. Gate `auto`; aprobación del Humano registrada
  2026-12-04 y tarea marcada COMPLETED. Siguiente: TASK-06 (auditoría de cierre,
  Revisor en sesión aparte), gate humano.

## 2026-12-04 — 04-prensa-directorio TASK-06 (Revisor, solo lectura)

- Entregable: auditoría de cierre de la feature. Verify completo en verde:
  BD+init idempotente; ruff (94 archivos); 93 pytest; eslint+tsc; build
  (1.53 MB); 44 deps sin deriva; RLS en 15 tablas con org_isolation + FORCE.
- Diff acotado (`105255e..HEAD`, 37 archivos): todo el código de producto cae
  en los `allowed_files` acumulados (`backend/apps/prensa/`, `backend/tests/`,
  `backend/config/`, `frontend/src/`); sin cambios en lockfiles, `pyproject.toml`,
  `package.json`, `scripts/` ni CI. Config tocada: +2 líneas (INSTALLED_APPS en
  `settings/base.py` y montaje `/api/v1/prensa/` en `config/urls.py`), ambas
  autorizadas y documentadas como corrección en `task.md`. Fuera de producto
  solo bookkeeping (`progress/`, `spec/features/04-prensa-directorio/plan.md` y
  `task.md`; `plan.md` con **supersede** del endpoint de contactos).
- Checklist: CA-01 OK (folio correlativo por org); CA-02 OK (historial
  append-only con REVOKE de UPDATE/DELETE a `sigot_app`); CA-03 OK (CLABE con
  dígito verificador, cifrado en reposo, enmascarado y revelado auditado);
  CA-04 OK (archivar individual/múltiple ≤20, oculta, reversible, bloqueo por
  obligaciones vía servicio stub); CA-05 OK (eliminar solo Admin, archivado
  previo + folio, cascada a contactos/cuentas, `audit_log`); CA-06 OK
  (reasignación en bloque en una transacción); CA-08 OK (seed 126 con variedad
  e idempotencia).
- **Veredicto: CON HALLAZGOS (1).** CA-07: en `MedioList.tsx` a 375 px siguen
  visibles columnas de ancho fijo (`folio`+`nombre`+`estatus`+`archivado`+
  `acciones`+checkbox ≈ 690 px) que fuerzan scroll horizontal dentro del
  `DataGrid`; `MedioShow`/`MedioForm` sí usan layouts `xs:1fr` responsivos.
- Gate humano (cierre de feature): `READY_FOR_REVIEW`, pendiente de decisión del
  Humano. No se modifica código (Revisor solo lectura).

## 2026-12-04 — Aprobación del Humano (04-prensa-directorio TASK-06)

- **Decisión del Humano (2026-12-04):** aprueba el cierre de la feature
  04-prensa-directorio aun con el hallazgo CA-07 (scroll interno del DataGrid en
  móvil), aceptándolo como no bloqueante para esta iteración. TASK-06 pasa a
  COMPLETED.

## 2026-12-04 — Cierre de feature 04-prensa-directorio (métricas y proceso)

- Métricas (aproximadas, ley 12): tokens ~70–90k (estimado, no instrumentado,
  incluye la auditoría y su re-verify); tiempo ~1 sesión intensa. Subtareas de
  corrección: 0 en código; 1 ISSUE de planeación resuelto por el Orquestador con
  TASK-04B (endpoint de contactos ausente; **supersede** de la secuencia
  original); 1 hallazgo de auditoría (CA-07) aceptado por el Humano como no
  bloqueante.
- Mejora de proceso aplicada: auditoría de cierre en sesión aparte (Revisor solo
  lectura) con verify completo verde, diff acotado a los `allowed_files`
  acumulados, cero deps/config no autorizados y checklist CA-01…CA-08; el
  hallazgo CA-07 se detectó por inspección del código de UI, que el verify
  automático no cubre.
- Estado: **feature 04-prensa-directorio CERRADA** (aprobación del Humano
  2026-12-04). Siguiente: 05-prensa-pagos (desbloqueada por la ley 11; el
  Orquestador puede ratificar su `plan.md`).

## 2026-12-04 — ISSUE (02-core-auth, hotfix): login roto en runtime por privilegios en `core_audit_log`

- Origen: prueba manual del Humano del entorno dev completo (feature 04 cerrada).
- Síntoma: `POST /api/v1/auth/login` responde 500; credenciales válidas.
- Causa raíz: `apps/core/audit.py::log()` hace
  `AuditLog.objects...select_for_update().first()`; `SELECT ... FOR UPDATE`
  exige privilegio UPDATE, pero la migración `0003_auditlog.py` (append-only,
  CA-02) hace `REVOKE UPDATE, DELETE ... FROM sigot_app`. El lock de AuditLog
  es redundante: `Organization.objects.select_for_update()` ya es el mutex por
  organización que serializa la cadena.
- Por qué no lo detectó verify: pytest corre como `sigot_migrate`
  (`DATABASE_URL_MIGRATE`), que tiene UPDATE; el rol de runtime `sigot_app`
  nunca se ejercita en este camino. **Deuda de proceso registrada:** verify
  debe incluir al menos un test de humo de autenticación ejecutado como
  `sigot_app`.
- Vía: formal. Se abre `02-core-auth` TASK-HOTFIX-01 (gate humano: auth).

## 2026-12-04 — 02-core-auth TASK-HOTFIX-01 (Trabajador)

- Entregable: eliminado el `select_for_update()` sobre `AuditLog` en
  `audit.log()` (el mutex por organización sobre `Organization` ya serializa
  la cadena; el lock era redundante e ilegal para `sigot_app`, que tiene
  UPDATE revocado en la tabla append-only). Nuevo test de regresión
  `test_runtime_role_can_append_via_the_log_sql_pattern`: ejecuta como
  `sigot_app` el patrón SQL exacto de `audit.log()` (SELECT sin lock +
  INSERT) y fija que `FOR UPDATE` sigue denegado.
- Archivos: backend/apps/core/audit.py, backend/tests/test_audit_log.py.
  Todos ⊆ allowed_files. Bookkeeping: progress/current-task.json,
  progress/history.md, spec/features/02-core-auth/task.md.
- Verify: OK al 3er intento (1.º ruff format; 2.º contexto RLS por autocommit
  en el test nuevo; 3.º verde completo: ruff, 94 pytest, eslint+tsc, build,
  44 deps sin deriva, RLS 15 tablas). Validación runtime: login real
  `admin@demo.test` → HTTP 200 con JWT.
- Desviaciones: ninguna. Gate `humano` (auth) → READY_FOR_REVIEW; se detiene
  a la espera de aprobación del Humano.

## 2026-12-04 — Aprobación del Humano (02-core-auth TASK-HOTFIX-01)

- **Decisión del Humano (2026-12-04):** aprueba el hotfix tras validar el
  acceso end-to-end (registro, login y directorio funcionando). TASK-HOTFIX-01
  pasa a COMPLETED.
- Puntero restaurado: `current-task.json` vuelve a `05-prensa-pagos` IDLE.

## 2026-12-04 — ISSUE (proceso/DX): fricciones del arranque en frío del entorno dev

- Origen: aprobado por el Humano 2026-12-04 tras la sesión de prueba manual del
  entorno completo. Hallazgos detectados durante el aprovisionamiento de la
  organización demo; ninguno bloqueante una vez conocida la ruta.
- **DX-1 — Sin alta codificada de la primera organización.** No existe comando
  ni documentación para crear el primer tenant; se resolvió por shell de
  Django con `set_config('app.current_org_id', ...)` manual dentro de una
  transacción (la FORCE RLS de `core_organization` lo exige). Candidato:
  comando `create_organization` (o seed de arranque DEV) que encapsule ese
  patrón.
- **DX-2 — `seed_catalogos` solo corre como rol de migración.** `sigot_app`
  tiene solo SELECT en catálogos (por diseño, 03-core-soporte), pero
  `seed_prensa_demo` invoca `seed_catalogos` internamente y falla con
  `permission denied` si se corre con el rol de runtime. Ruta actual:
  `DATABASE_URL=$DATABASE_URL_MIGRATE python manage.py seed_catalogos` antes
  del seed de prensa. Candidato: documentarlo en el comando/Makefile o
  parametrizar el seed para usar la conexión de migración.
- **DX-3 — El proxy de Vite no refleja cambios de config en caliente.** El
  contenedor frontend quedó sirviendo una config vieja sin el proxy `/api`
  (404 en `/api/v1/auth/register`) hasta `docker compose restart frontend`.
  Candidato: nota en Makefile/docs (o healthcheck que valide el proxy).
- **Deuda de proceso (ya anotada en el ISSUE del hotfix, se ratifica aquí):**
  verify corre pytest como `sigot_migrate` y no ejercita el rol de runtime
  `sigot_app`; el hotfix 2026-12-04 añadió un test con ese rol, pero falta una
  puerta sistemática (p. ej. humo de autenticación como `sigot_app` en
  verify.sh).
- Estado: registrados; a la espera de priorización del Humano (no hay tarea
  activa; `current-task.json` sigue en 05-prensa-pagos IDLE).

## 2026-12-04 — Ratificación del plan de 05-prensa-pagos (Orquestador)

- Ley 11: desbloqueada (04 cerrada con auditoría verde + aprobación del
  Humano). Plan y tareas revisados contra los aprendizajes de 04 y del hotfix.
- Ajustes aplicados a `task.md` (marcados con **supersede** en TASK-01):
  (1) vacío de planeación — el plan §Anulación exige "tabla de notificaciones
  mínima" y `LineaPago` referencia `forma_pago` (catálogo propio), pero
  TASK-01 no listaba `Notificacion` ni `FormaPago`; se añaden;
  (2) se aclara que `backend/config/` NO hace falta (app ya registrada y
  montada en 04);
  (3) **mejora de proceso de la feature (ley 12):** tests de privilegios de
  runtime como `sigot_app` en TASK-01 (patrón del hotfix 2026-12-04), para que
  verify deje de enmascarar errores de privilegios del rol de runtime.
- Verificado: `StoredFile` (03-core-soporte) existe para `Evidencia`;
  `tiene_obligaciones_abiertas` (stub de 04) se implementa en TASK-02.
- Estado: plan RATIFICADO. `current-task.json` sigue IDLE; TASK-01 lista para
  `/start-task` (gate humano: migraciones/DDL).
