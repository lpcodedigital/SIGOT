# Plan técnico — 05-prensa-pagos

> Contratos y decisiones. El Trabajador implementa.

## Modelos (app `prensa`)

- `ObligacionPago`: medio FK, periodo (date, día 1 del mes),
  fecha_programada (date), monto_establecido (Decimal), cancelada (bool) +
  motivo. Unique(medio, periodo). RLS estándar.
- `Pago`: medio FK (SET_NULL) + snapshot (medio_folio, medio_nombre,
  banco_last4) para sobrevivir al borrado definitivo; fecha_real (no futura),
  fecha_registro (auto), estado (registrado/anulado), observaciones,
  anulacion_motivo FK, anulacion_nota, anulado_por, anulado_en.
- `LineaPago`: pago FK, forma_pago FK (catálogo propio), cuenta FK
  (nullable = efectivo), monto (Decimal), referencia.
- `PagoPeriodo`: pago FK, obligacion FK, monto_establecido (snapshot),
  monto_pagado, observacion. Unique(obligacion) filtrado a pagos registrados.
- `Evidencia`: pago FK, file FK (StoredFile), subido_por.
- `MotivoAnulacion`: catálogo propio por org.
- `CorreccionPago`: pago FK, campo, valor_anterior, valor_nuevo, usuario,
  created_at (historial de correcciones).

## Estado calculado (decisión clave)

Sin campo persistido. Queryset anotado:
`cancelada → "cancelado"; existe PagoPeriodo de pago registrado → "pagado";
fecha_programada < hoy → "vencido"; si no → "pendiente"`. "Parcial" solo
entra si `organizations.config.estado_parcial = true`. Vista SQL
`v_obligacion_estado` para reportes (feature 06).

## Generación de obligaciones (servicio)

`generar_obligaciones(medio, hasta=hoy)`: desde `mes_inicio`, paso mensual
(o única si recurrencia=una_vez), fecha_programada = mes siguiente al periodo
con `dia_pago` (clamp al último día del mes), monto_establecido = monto_base
vigente. Solo medios en estatus **activo**. El alta con adeudo muestra la
tabla editable por fila antes de confirmar (endpoint de preview + confirm).

## Cuadre y validaciones

- Serializer de pago: suma(líneas) == suma(periodos.monto_pagado). Si no
  cuadra: `regla_cuadre=bloqueo` → 400; `advertencia` → se guarda con flag.
  CHECK en BD como segunda línea (bloqueo duro solo cuando la org lo exige;
  la validación de aplicación es la fuente, la BD refuerza).
- `monto_pagado != monto_establecido` → `observacion` obligatoria por
  periodo + flag `con_diferencia` en el pago.
- `fecha_real > hoy` → 400.

## Anulación y corrección

- `POST /pagos/{id}/anular` {motivo_id, nota}: transacción completa → estado
  anulado (conserva líneas, periodos, evidencias); las obligaciones vuelven a
  su estado calculado; entrada en `audit_log` + aviso en sistema al
  responsable y admins (tabla de notificaciones mínima: usuario, texto,
  leída, created_at).
- `POST /pagos/{id}/corregir` {campo, valor}: solo campos permitidos
  (referencia, observaciones); escribe `CorreccionPago`.

## Permisos por rol (del anexo)

- Admin/Editor: todo lo anterior. Visor: solo lectura (bancarios
  enmascarados). Responsable de pago (grupo de permisos en iteración 2; en
  esta feature: usuario asignado como `responsable` del medio): ve y registra
  pagos/evidencia SOLO de sus medios — filtro por `responsable=request.user`
  en una vista dedicada `/api/v1/prensa/mis-medios/`.

## Frontend

- Vista de obligaciones del medio (tabla editable por fila en el alta con
  adeudo), selector multi-mes para pagar, wizard de pago (líneas + periodos +
  evidencia), detalle de pago con las tres fechas, diálogo de anulación
  (motivo + nota), badge de "con diferencia".
- Subida de evidencia con `<input type="file" accept="image/*,.pdf"
  capture>` para cámara/galería del celular; preview y compresión indicada.
- Vista "Mis medios" para el responsable, pensada para móvil primero.
