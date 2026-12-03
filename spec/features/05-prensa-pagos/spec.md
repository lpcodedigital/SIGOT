# Feature 05 — Prensa: Obligaciones y pagos

## Objetivo

El corazón financiero del módulo: generación de obligaciones mensuales a mes
vencido y registro de pagos con líneas, evidencia, multi-mes, anulación y
corrección — todo con las reglas del anexo.

## Reglas de negocio (del anexo, fuente de verdad)

**Obligaciones:**
1. Al dar de alta un medio se definen monto base, día de pago y recurrencia
   (UI: "una vez" y "mensual"; el modelo soporta las demás).
2. Pago a **mes vencido**: periodo enero → fecha programada 1 de febrero.
   Periodo y fecha programada son datos distintos.
3. Día inexistente en un mes (31 en febrero) → último día del mes.
4. Cada obligación guarda su propio `monto_establecido` al generarse; un
   cambio de monto base aplica solo a obligaciones futuras.
5. Alta con adeudo: se captura "mes de inicio" y el sistema genera las
   obligaciones atrasadas hasta hoy, con tabla editable por fila. Registrar
   meses ya pagados antes del sistema es opcional.
6. **"Vencido" se calcula**: fecha programada pasada y sin pagar. El estado
   NUNCA se guarda a mano.
7. Se puede pagar un mes reciente sin haber pagado uno anterior; el sistema
   AVISA que hay meses más antiguos pendientes.

**Pagos:**
1. Un pago (transacción) tiene una o varias líneas (forma de pago, cuenta
   destino, monto, referencia, evidencia) y cubre uno o varios periodos,
   cada uno con monto establecido y monto pagado.
2. **Regla de cuadre**: suma de líneas = suma de montos pagados por periodo.
   Por defecto BLOQUEA el guardado; `organizations.config.regla_cuadre`
   puede cambiarlo a solo advertencia (misión, principio 5).
3. Monto pagado se precarga con el establecido y es editable; si difiere:
   se acepta como pagado con **observación obligatoria**, alerta visible y
   aparece en el reporte de "pagos con diferencia" (feature 06). La
   diferencia NO queda como deuda.
4. Tres fechas: programada (de la obligación), real de pago (default hoy,
   editable, NUNCA futura) y de registro (automática, no editable). El
   historial muestra las tres.
5. Evidencia opcional: PDF/JPG/PNG, máx 5 MB por archivo y 5 archivos por
   pago, compresión automática (feature 03). Una evidencia puede compartirse
   entre varios periodos (va ligada al pago).
6. Estados: pendiente, pagado, vencido, parcial, cancelado. **"Parcial"
   apagado por defecto**; disponible vía `organizations.config.estado_parcial`.
7. Nadie aprueba pagos; solo se registran.

**Corregir y anular:**
1. Corregir = errores menores (p. ej. referencia); deja historial de cambios.
2. Anular = pagos que no debieron registrarse. Exige motivo (catálogo +
   nota), conserva montos/evidencias/autor/fecha, no borra nada.
3. Si el pago cubría varios meses, se anula la transacción completa y luego
   se registra el pago correcto.
4. Al anular, cada obligación vuelve a vencido/pendiente según su fecha
   programada; se avisa al responsable y a los administradores (aviso en
   sistema; correo llega con feature 07).

## Alcance (in / out)

**In:** modelos + generación de obligaciones + API + frontend (incluye vista
del responsable de pago y subida de evidencia desde celular).
**Out:** reportes y exportación (06), recordatorios (10).

## Criterios de aceptación

- CA-01: alta de medio con mes de inicio atrasado genera las obligaciones
  hasta hoy, editables por fila antes de confirmar; día 31 → último día.
- CA-02: el estado de la obligación es calculado en consulta (pendiente /
  pagado / vencido / cancelado; parcial solo si la org lo activa) y NINGÚN
  campo de BD lo persiste.
- CA-03: pago de 3 meses con 2 líneas que cuadra → se guarda; sin cuadrar →
  bloqueado (org por defecto) o advertido (org con regla_cuadre=advertencia).
- CA-04: monto pagado ≠ establecido → exige observación, queda marcado como
  pago con diferencia y la obligación queda pagada (sin deuda residual).
- CA-05: fecha real futura → rechazada. Las tres fechas se muestran en el
  detalle del pago.
- CA-06: anular exige motivo (catálogo + nota), conserva todo, libera las
  obligaciones a su estado calculado y registra el aviso en bitácora.
- CA-07: corregir una referencia deja historial del cambio (antes/después).
- CA-08: evidencia: máx 5 archivos, 5 MB, tipos permitidos; compartida entre
  periodos del mismo pago; subida usable desde celular (input con cámara).
- CA-09: el responsable de pago solo ve/opera sus medios asignados.
- CA-10: al pagar un mes reciente con meses antiguos pendientes, el sistema
  muestra el aviso.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Estado calculado deriva del guardado | No hay campo estado: CASE en queryset anotado + vista SQL para reportes |
| Cuadre en flotantes | Todo monto en `DecimalField`; comparación exacta en serializer + CHECK en BD |
| Concurrencia al pagar la misma obligación | Unique constraint pago_periodo(obligacion) para pagos registrados |
