# Tareas — 01-core-tenancy

Estados: TODO | IN_PROGRESS | READY_FOR_REVIEW | COMPLETED
Reglas: el Trabajador solo toca `allowed_files`; gates según AGENTS.md ley 5.

## TASK-01 — Modelos Organization y User mínimo
- [x] Estado: COMPLETED
- Gate: humano (migraciones/DDL)
- allowed_files: ["backend/apps/core/", "backend/config/"]
- Entregable: app `core` con `Organization` (config JSONB validada) y `User`
  custom mínimo (email, organization FK, role); `AUTH_USER_MODEL`
  configurado; migraciones con el patrón RLS del plan §SQL aplicado a ambas
  tablas; tests de modelo (validación de config, FK protect).
- Verify: ruff, pytest, cobertura RLS (paso 6 aún no existe: verificar la
  query de pg_policies en el propio test de esta tarea).

## TASK-02 — Migración base de privilegios
- [ ] Estado: TODO
- Gate: humano (DDL/seguridad)
- allowed_files: ["backend/apps/core/migrations/"]
- Entregable: migración RunSQL con `ALTER DEFAULT PRIVILEGES` (tablas y
  secuencias) para `sigot_app`; test que confirma que `sigot_app` tiene
  SELECT/INSERT/UPDATE/DELETE en tablas nuevas creadas después del default.
- Verify: pytest; el test de privilegios pasa como sigot_app.

## TASK-03 — audit_log append-only
- [ ] Estado: TODO
- Gate: humano (seguridad/DDL)
- allowed_files: ["backend/apps/core/", "backend/tests/"]
- Entregable: modelo `AuditLog` con hash encadenado e inserción con lock;
  `REVOKE UPDATE, DELETE` explícito posterior a los default privileges;
  API interna `audit.log()`; tests: cadena de hash íntegra, UPDATE/DELETE
  como sigot_app → permission denied, concurrencia básica (2 inserciones).
- Verify: pytest.

## TASK-04 — Contexto de tenant + Manager (falla cerrada)
- [ ] Estado: TODO
- Gate: humano (seguridad)
- allowed_files: ["backend/apps/core/", "backend/config/", "backend/tests/"]
- Entregable: `ATOMIC_REQUESTS`; `TenantAPIView` con `SET LOCAL` post-auth;
  `OrganizationManager` con thread-local; tests: request sin contexto → cero
  filas; con contexto → solo su org; Admin filtrado por org.
- Verify: pytest (los tests de falla cerrada son parte del criterio).

## TASK-05 — Test de aislamiento + paso 6 de verify
- [ ] Estado: TODO
- Gate: humano (seguridad)
- allowed_files: ["backend/tests/", "scripts/verify.sh", "pyproject.toml"]
- Entregable: corregir el punto ciego de verify (hallazgo de TASK-01,
  registrado en history.md): `testpaths` en `pyproject.toml` pasa de
  `["backend/tests"]` a `["backend"]` para que pytest descubra también
  `backend/apps/*/tests/`. Además: `test_rls_isolation.py` con los tres
  controles de CA-01 (transactional_db, conexión como sigot_app); paso 6 de
  verify.sh (cobertura RLS vía pg_policies).
- Verify: verify.sh completo en verde, incluido el paso 6, corriendo todos
  los tests del backend (apps + backend/tests/).
- Nota de trazabilidad (2026-12-03): el Orquestador amplía los
  `allowed_files` de esta tarea con `pyproject.toml` por decisión del Humano,
  tras el hallazgo de proceso reportado por el Trabajador en TASK-01
  (verify.sh no ejecutaba los tests de `backend/apps/core/`).

## TASK-06 — Auditoría de cierre (Revisor, solo lectura)
- [ ] Estado: TODO
- Gate: humano (cierre de feature)
- allowed_files: []
- Entregable: verify completo; diff acotado a los allowed_files acumulados
  de la feature; cero deps/config fuera de tech-stack.md; checklist
  CA-01…CA-05; veredicto verde o hallazgos. **Mejora de proceso de la
  feature: estrenar el Revisor como sesión aparte** (regla del roadmap).
- Verify: veredicto del Revisor + aprobación del Humano.

## Cierre de fase

- Métricas en history.md (tokens, tiempo, correcciones).
- Siguiente: 02-core-auth.
