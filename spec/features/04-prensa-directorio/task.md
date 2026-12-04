# Tareas — 04-prensa-directorio

## TASK-01 — Modelos del directorio + catálogos propios
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (migraciones/DDL)
- allowed_files: ["backend/apps/prensa/", "backend/tests/", "backend/config/"]
  (**Corrección 2026-12-04:** `backend/config/` añadido para registrar
  `apps.prensa` en `INSTALLED_APPS`; **supersede** la lista original. Ver ISSUE
  en history.md.)
- Entregable: `Medio`, `FolioSeq`, `HistorialPostura` (append-only),
  `Contacto`, `CuentaBancaria`, `TipoMedio`, `Rubro` con migraciones y
  políticas RLS; REVOKE para historial; tests de modelo (folio único por
  org, correlativo por org independiente, historial append-only).
- Verify: pytest + paso 6 (cobertura RLS).

## TASK-02 — API del directorio + validación CLABE
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (lógica de negocio)
- allowed_files: ["backend/apps/prensa/", "backend/tests/", "backend/config/"]
  (**Corrección 2026-12-04:** `backend/config/` añadido para montar
  `/api/v1/prensa/` en `config/urls.py`; **supersede** la lista original. Ver
  ISSUE en history.md.)
- Entregable: serializers/viewsets con filtros y paginación; asignación de
  folio con lock; cambio de postura con historial; CLABE con dígito
  verificador; cuentas enmascaradas por defecto; tests de CA-01, CA-02, CA-03.
- Verify: pytest.

## TASK-03 — Archivar, eliminar y reasignar
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (lógica de negocio)
- allowed_files: ["backend/apps/prensa/", "backend/tests/", "backend/config/"]
  (**Corrección preventiva 2026-12-04:** `backend/config/` añadido por si las
  acciones requieren tocar el montaje de rutas; **supersede** la lista
  original. Ver ISSUE en history.md.)
- Entregable: acciones de archivar (individual y ≤ 20), eliminar definitivo
  (Admin, archivado previo, confirmación por folio, borra contactos/cuentas),
  reasignación en bloque; servicio `tiene_obligaciones_abiertas` (stub False
  con interfaz estable); tests de CA-04, CA-05, CA-06.
- Verify: pytest.

## TASK-04 — Frontend Refine del directorio
- [x] Estado: COMPLETED (gate auto 2026-12-04)
- Gate: auto
- allowed_files: ["frontend/src/"]
- Entregable: recurso `medios` (lista con filtros, create/edit, show con
  tabs), diálogos de archivar/eliminar con confirmación por folio, componente
  de revelado de CLABE (auto-oculta, copiar); responsivo móvil (CA-07).
- Verify: eslint, tsc, build.

## TASK-04B — API y UI de contactos del medio
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (lógica de negocio / API)
- allowed_files: ["backend/apps/prensa/", "backend/tests/", "backend/config/", "frontend/src/"]
  (**Corrección 2026-12-04:** tarea añadida por vacío de planeación — el plan
  exigía tab Contactos en el show pero ninguna tarea definió su endpoint;
  **supersede** la secuencia original TASK-04 → TASK-05. Ver ISSUE en
  history.md.)
- Entregable: endpoints anidados `medios/{id}/contactos/` (CRUD; un solo
  `principal` por medio vía constraint parcial `prensa_contacto_principal_uniq`;
  teléfonos/correos/redes del contacto vía app `genericos`), tests de API, y
  tab Contactos de `MedioShow` consumiendo el endpoint (reemplaza el aviso).
- Verify: pytest + eslint + tsc + build.

## TASK-05 — Seed sintético de ~126 medios
- [x] Estado: COMPLETED (gate auto, aprobada por el Humano 2026-12-04)
- Gate: auto
- allowed_files: ["backend/apps/prensa/management/"]
- Entregable: comando `seed_prensa_demo` (datos ficticios, variedad de
  estatus/posturas, municipios de Yucatán); documentado como solo DEV/staging.
- Verify: pytest (el seed corre contra la BD de test sin error) + CA-08.

## TASK-06 — Auditoría de cierre (Revisor, solo lectura)
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04; hallazgo CA-07 aceptado como no bloqueante)
- Gate: humano (cierre de feature)
- allowed_files: []
- Entregable: verify completo; diff acotado; cero deps/config no autorizados;
  checklist CA-01…CA-08; veredicto.
- Verify: veredicto del Revisor + aprobación del Humano.

## Cierre de fase

- Métricas en history.md. Siguiente: 05-prensa-pagos.
