# Plan técnico — 04-prensa-directorio

> Contratos y decisiones. El Trabajador implementa.

## Modelos (app `prensa`)

- `Medio`: org FK, folio (único por org), nombre, tipo_medio FK, rubro FK,
  responsable FK (User), municipio FK + localidad FK (nullable, catálogos),
  postura (choices), estatus (choices), monto_base (decimal, nullable),
  dia_pago (1–31, nullable), recurrencia (una_vez/mensual en UI; el modelo
  admite el resto), mes_inicio (date, nullable), archivado (bool),
  timestamps. **Política RLS obligatoria** (patrón feature 01).
- `FolioSeq`: org FK único, último número. Asignación en transacción con
  `SELECT ... FOR UPDATE` (get_or_create + lock).
- `HistorialPostura`: medio FK, anterior, nueva, nota, usuario FK,
  created_at. Append-only (misma protección conceptual que audit_log: sin
  UPDATE/DELETE para sigot_app).
- `Contacto`: medio FK, nombre, principal. Teléfonos/correos/redes del
  contacto vía app `genericos`.
- `CuentaBancaria`: medio FK, banco FK, titular, rfc (nullable),
  `clabe` (EncryptedTextField), `clabe_last4`, `tarjeta`
  (EncryptedTextField, nullable), principal, activa. Validación de dígito
  verificador CLABE en el serializer.
- Catálogos propios (org-scoped, editables): `TipoMedio` (5 valores
  precargados), `Rubro` (id, nombre, descripción).

## API (contratos)

- `/api/v1/prensa/medios/` CRUD + acciones: `POST {id}/archivar`,
  `POST archivar-multiple` (≤ 20), `DELETE {id}` (eliminar definitivo,
  body {folio_confirmacion}), `POST {id}/postura` (cambio con nota),
  `GET {id}/historial-postura`.
- `/api/v1/prensa/medios/{id}/cuentas/` CRUD; revelado por endpoint de
  feature 03.
- `/api/v1/prensa/medios/{id}/contactos/` CRUD (contactos del medio; un solo
  `principal` por constraint parcial; canales — teléfonos/correos/redes — vía
  app `genericos`). (**supersede** 2026-12-04: endpoint omitido en la redacción
  original del plan; vacío detectado en la entrega de TASK-04 — la tab
  Contactos del show no tenía API que consumir. Decisión del Humano: resolver
  con TASK-04B antes de TASK-05.)
- `POST /api/v1/prensa/reasignar-responsable` {usuario_origen,
  usuario_destino} (solo Admin).
- Filtros (django-filter): folio, nombre (icontains), tipo, rubro, estatus,
  postura, responsable, municipio, archivado. Paginación DRF estándar.
- Serializer de cuentas: enmascarado por defecto; exportaciones siempre
  enmascaradas en esta iteración.

## Servicio de bloqueo (interfaz estable)

`prensa.services.tiene_obligaciones_abiertas(medio) -> bool`: en esta feature
devuelve False (05 aún no existe); 05 lo implementa. Archivar/eliminar lo
invocan — la regla del anexo queda cableada desde el inicio.

## Frontend (Refine)

- Recurso `medios`: lista con filtros (DataGrid), create/edit con
  react-hook-form, show con tabs (datos, contactos, cuentas, historial de
  postura). Botones de archivar/eliminar con diálogos de confirmación
  (eliminar pide teclear el folio). Responsivo: lista con columnas
  adaptativas; formularios a una columna en móvil.
- Componente de revelado de CLABE (botón revelar → se oculta solo a los
  segundos, con opción de copiar).

## Seed sintético

Comando `seed_prensa_demo`: ~126 medios sintéticos (nombres ficticios,
mezcla de estatus/posturas/municipios de Yucatán), solo para DEV/staging
(misión, principio 4). Marcado como comando de desarrollo.
