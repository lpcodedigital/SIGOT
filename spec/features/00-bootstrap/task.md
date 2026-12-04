# Tareas — 00-bootstrap

Estados: TODO | IN_PROGRESS | READY_FOR_REVIEW | COMPLETED
Reglas: el Trabajador solo toca `allowed_files`; gates según AGENTS.md ley 5.

## TASK-01 — Repo git y verificación del arnés
- [x] Estado: COMPLETED
- Gate: auto
- allowed_files: []
- Entregable: `git init` ejecutado y verificación de que existen `AGENTS.md`,
  `.gitignore` (ya escrito por el Orquestador el 2026-12-02), `spec/`,
  `progress/`, `.opencode/command/` y que `current-task.json` es JSON válido.
  Tarea de pura verificación: no crea ni modifica archivos.
- Verify: JSON válido; git repo inicializado.

## TASK-02 — Backend Django arrancando
- [x] Estado: COMPLETED
- Gate: auto
- allowed_files: ["backend/", "pyproject.toml", "uv.lock", ".env.example"]
- Entregable: proyecto Django con uv (ver plan §Backend), settings
  base/dev/prod, health check con chequeo de BD, `test_smoke.py` verde,
  ruff configurado, dependencias EXACTAS de tech-stack.md en pyproject, y
  `.env.example` en la raíz con las variables del catálogo del plan §Backend
  vigentes en esta feature (plantilla SIN valores).
  (**Corrección 2026-12-03:** `.env.example` añadido a allowed_files; el plan
  ya lo declaraba entregable de TASK-02 pero el archivo faltaba aquí.
  Hallazgo reportado por el Trabajador, registrado en history.md.)
- Verify: pasos 1 y 2 (ruff, pytest) pasan.

## TASK-03 — Frontend Vite + Refine + MUI (tarea humo)
- [x] Estado: COMPLETED
- Gate: auto
- allowed_files: ["frontend/"]
- Entregable: Refine 5 + dataProvider axios; página `/health` consumiendo la
  API; eslint flat config + prettier + vitest; build de producción OK con las
  versiones EXACTAS de tech-stack.md (MUI 6.5.0, Node 26). Cualquier
  discrepancia de versiones → `/log-issue`, NO cambiar versiones.
- Verify: pasos 3 y 4 (eslint, tsc, build) pasan.

## TASK-04 — Docker Compose dev + init de BD (roles y PostGIS)
- [x] Estado: COMPLETED
- Gate: humano (infra)
- allowed_files: ["infra/", "backend/Dockerfile", "frontend/Dockerfile", ".env.example", "Makefile"]
- Entregable: compose base + override dev; `db` con healthcheck e imagen
  pineada por digest; `infra/db/init/010-roles.sql` idempotente (roles sin
  BYPASSRLS + extensión postgis + grant en template1); backend y frontend
  levantan contra la db; `CREATE EXTENSION postgis` verificado con
  `SELECT PostGIS_Version()`; `Makefile` en la raíz con los targets del plan
  (dev, down, init-db, verify, test, lint, migrate, shell, logs, seed,
  clean).
- Verify: `docker compose up` limpio desde cero (volúmenes borrados) y
  el init script es reejecutable sin error (idempotencia).

## TASK-05 — verify.sh + CI
- [x] Estado: COMPLETED
- Gate: humano (config)
- allowed_files: ["scripts/verify.sh", ".github/workflows/"]
- Entregable: verify.sh fail-fast con los 5 pasos del plan; workflow de
  GitHub Actions que reproduce la ruta local (compose + init + verify);
  instrucciones de protección de rama documentadas en el workflow (comentario).
- Verify: CI verde en un PR de prueba (o evidencia local equivalente si aún
  no hay remoto; se anota en history.md).

## TASK-06 — Tarea de prueba de punta a punta + cierre de feature
- [x] Estado: COMPLETED
- Gate: humano (cierre de feature)
- allowed_files: ["backend/config/", "frontend/src/pages/"]
- Entregable: una mejora mínima real (health devuelve `version` desde
  settings y la página humo la muestra) ejecutada SOLO mediante el ciclo
  `/start-task` → implementación → verify → `/close-task`. Después, el
  **Revisor** (sesión aparte, solo lectura) ejecuta la auditoría: verify
  completo, archivos tocados ⊆ allowed_files acumulados, cero deps fuera de
  tech-stack.md, checklist CA-01…CA-06.
- Verify: history.md muestra el ciclo completo; veredicto del Revisor verde.

## Cierre de fase (tras aprobación del Humano de TASK-06)

- Anotar en history.md: subtareas de corrección, tokens aproximados, tiempo,
  y la mejora de proceso aplicada (AGENTS.md ley 12).
- Siguiente: 01-core-tenancy.
