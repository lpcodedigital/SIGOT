# Tareas — 02-core-auth

## TASK-01 — Endpoints JWT con cookie HttpOnly
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (auth)
- allowed_files: ["backend/apps/core/", "backend/config/", "backend/tests/"]
- Entregable: login/refresh/logout/me según contratos del plan; rotación con
  blacklist; cookie HttpOnly/Secure/SameSite; tests de CA-01 y CA-02.
- Verify: pytest (incluye tests de rotación y revocación).

## TASK-02 — Invitación por comando + registro
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (auth)
- allowed_files: ["backend/apps/core/", "backend/tests/"]
- Entregable: modelo `Invitation` (token hasheado, un solo uso, 72 h),
  comando `create_invitation`, endpoint `register`; tests de CA-04.
- Verify: pytest.

## TASK-03 — Roles y permisos base
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (auth)
- allowed_files: ["backend/apps/core/", "backend/tests/"]
- Entregable: `IsAdmin/IsEditor/IsViewer` en `core/permissions.py`; logins
  (éxito/fallo) escritos en `audit_log`; tests de CA-03 y CA-05.
- Verify: pytest.

## TASK-04 — Frontend: login + authProvider + registro
- [x] Estado: COMPLETED (gate auto aprobado por el Humano 2026-12-04)
- Gate: auto
- allowed_files: ["frontend/src/"]
- Entregable: página login (MUI), authProvider de Refine, guard de rutas,
  página `/register?token=`, proxy de Vite a `/api`. Build verde.
- Verify: eslint, tsc, build.

## TASK-05 — Auditoría de cierre (Revisor, solo lectura)
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (cierre de feature)
- allowed_files: []
- Entregable: verify completo; diff acotado; cero deps/config no autorizados;
  checklist CA-01…CA-05; veredicto.
- Verify: veredicto del Revisor + aprobación del Humano.

## Cierre de fase

- Métricas en history.md. Siguiente: 03-core-soporte.
