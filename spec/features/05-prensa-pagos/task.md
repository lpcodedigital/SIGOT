# Tareas — 05-prensa-pagos

## TASK-01 — Modelos de obligaciones y pagos
- [ ] Estado: TODO
- Gate: humano (migraciones/DDL)
- allowed_files: ["backend/apps/prensa/", "backend/tests/"]
  (sin `backend/config/`: `apps.prensa` ya está en INSTALLED_APPS y
  `/api/v1/prensa/` ya está montado desde 04 — ratificación 2026-12-04).
- Entregable: `ObligacionPago`, `Pago` (con snapshot), `LineaPago`,
  `PagoPeriodo`, `Evidencia` (FK a `core.StoredFile` de 03), `FormaPago`
  (catálogo propio por org), `MotivoAnulacion`, `CorreccionPago` y
  `Notificacion` (usuario, texto, leída, created_at — la tabla mínima de
  aviso en sistema que el plan §Anulación exige) con migraciones, políticas
  RLS, unique constraints y CHECKs del plan; tests de modelo (constraints,
  snapshots) **y tests de privilegios de runtime como `sigot_app`**
  (patrón del hotfix 2026-12-04: verificar que el rol de runtime puede
  leer/insertar lo que la app necesita).
  (**Ratificación 2026-12-04:** se añaden `FormaPago` y `Notificacion` a la
  lista — vacío detectado al ratificar, el plan los nombra pero la tarea no
  los listaba — y los tests como `sigot_app`; **supersede** la lista original
  de entregables.)
- Verify: pytest + paso 6 (cobertura RLS).

## TASK-02 — Generación de obligaciones + estado calculado
- [ ] Estado: TODO
- Gate: humano (lógica de negocio)
- allowed_files: ["backend/apps/prensa/", "backend/tests/"]
- Entregable: servicio `generar_obligaciones` (mes vencido, clamp de día,
  monto propio, solo activos, alta con adeudo con preview editable);
  queryset anotado de estado calculado + vista SQL `v_obligacion_estado`;
  implementación real de `tiene_obligaciones_abiertas` (cableada en 04);
  tests de CA-01 y CA-02 (incluye "31 de febrero").
- Verify: pytest.

## TASK-03 — API de pagos con cuadre y evidencia
- [ ] Estado: TODO
- Gate: humano (lógica de pagos)
- allowed_files: ["backend/apps/prensa/", "backend/tests/"]
- Entregable: endpoints de pago multi-línea/multi-mes; cuadre
  bloqueo/advertencia por `organizations.config`; diferencia con observación
  obligatoria y flag; tres fechas; evidencia (límites 5×5MB, tipos, ligada al
  pago); aviso de meses antiguos pendientes; vista `/mis-medios/` del
  responsable; tests de CA-03, CA-04, CA-05, CA-08, CA-09, CA-10.
- Verify: pytest.

## TASK-04 — Anulación y corrección
- [ ] Estado: TODO
- Gate: humano (lógica de pagos)
- allowed_files: ["backend/apps/prensa/", "backend/tests/"]
- Entregable: `anular` (motivo catálogo + nota, conserva todo, libera
  obligaciones, bitácora + aviso en sistema) y `corregir` (historial
  antes/después); tests de CA-06 y CA-07.
- Verify: pytest.

## TASK-05 — Frontend de pagos + evidencia móvil
- [ ] Estado: TODO
- Gate: auto
- allowed_files: ["frontend/src/"]
- Entregable: tabla editable de alta con adeudo, selector multi-mes, wizard
  de pago, detalle con tres fechas, diálogo de anulación, badge de
  diferencia, subida de evidencia con cámara/galería, vista "Mis medios"
  móvil-primero.
- Verify: eslint, tsc, build.

## TASK-06 — Auditoría de cierre (Revisor, solo lectura)
- [ ] Estado: TODO
- Gate: humano (cierre de feature)
- allowed_files: []
- Entregable: verify completo; diff acotado; cero deps/config no autorizados;
  checklist CA-01…CA-10; veredicto.
- Verify: veredicto del Revisor + aprobación del Humano.

## Cierre de fase

- Métricas en history.md. Con esta feature cerrada, el prototipo funcional
  del módulo Prensa queda completo (directorio + pagos). Siguiente:
  06-prensa-reportes (su spec se redacta por regla de bloqueo).
