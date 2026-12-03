# Feature 04 — Prensa: Directorio de medios

## Objetivo

El directorio operativo: capturar y consultar los ~126 medios con folio,
postura con historial, estatus, contactos y cuentas bancarias cifradas, más
archivar y eliminar definitivo con las reglas del anexo.

## Reglas de negocio (del anexo, fuente de verdad)

1. Folio consecutivo automático (`MED-0001`), único por organización, nunca
   cambia; es la llave para actualizar por CSV (futuro).
2. Solo medios en estatus **activo** generan obligaciones de pago (la
   generación es feature 05; aquí solo se respeta el estatus).
3. Medios sin pago mensual se registran con `monto_base` vacío.
4. Un medio tiene UN responsable de pago (FK a User); reasignación en bloque
   cuando un usuario se deshabilita.
5. Varios contactos (uno principal) y varias cuentas bancarias por medio.
   Ubicación ligada a catálogo INE (municipio obligatorio, localidad
   opcional).
6. Postura (a favor / neutral / en contra) con **historial append-only**
   (anterior, nueva, fecha, usuario, nota).
7. Estatus: activo, prospecto, sin convenio, terminado. `terminado` sigue
   visible pero deja de generar pagos.
8. **Archivar**: oculta de listados, conserva todo, reversible, admite
   selección múltiple (máx 20). **Eliminar definitivo**: solo Admin, de uno
   en uno, exige medio ya archivado + escribir el folio para confirmar;
   borra el medio, sus contactos y cuentas. Ambas se bloquean si hay
   obligaciones pendientes o vencidas (hasta pagarlas o cancelarlas).
9. Cuentas bancarias: banco (catálogo), titular, RFC opcional, CLABE de 18
   dígitos **validada (dígito verificador)**, tarjeta opcional; CLABE y
   tarjeta cifradas (feature 03), se muestran enmascaradas con revelado
   auditado; una cuenta `principal`.

## Alcance (in / out)

**In:** modelos + API + frontend Refine (list/create/edit/show) responsivo;
reasignación en bloque de responsable; seed sintético de ~126 medios.
**Out:** obligaciones y pagos (05), reportes (06), importación Excel (08).

## Criterios de aceptación

- CA-01: crear un medio genera folio correlativo por org; dos orgs tienen
  correlativos independientes (MED-0001 en ambas).
- CA-02: cambiar postura crea entrada en historial y nunca edita la anterior.
- CA-03: CLABE inválida (dígito verificador) es rechazada; válida se guarda
  cifrada y se muestra enmascarada; revelado queda en bitácora.
- CA-04: archivar (individual y múltiple ≤ 20) oculta de listados y es
  reversible; con obligaciones pendientes/vencidas → bloqueado con mensaje.
- CA-05: eliminar definitivo exige archivado previo + confirmación por folio;
  elimina medio/contactos/cuentas; queda registro en `audit_log`.
- CA-06: reasignar responsable en bloque (usuario deshabilitado) actualiza
  todos sus medios en una transacción.
- CA-07: la UI funciona en viewport móvil (375 px) sin scroll horizontal.
- CA-08: el seed crea ~126 medios sintéticos con variedad de estatus/posturas.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Folio duplicado por concurrencia | Tabla `folio_seq` por org + `SELECT ... FOR UPDATE` (una secuencia PG por org fue rechazada: multiplica objetos por cliente) |
| El bloqueo por obligaciones acopla 04 con 05 | La regla se implementa como servicio con interfaz estable; en 04 responde "sin obligaciones" hasta que 05 exista |
