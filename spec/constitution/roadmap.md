# Roadmap — Módulo Prensa

> Este roadmap es una cadena de dependencias con puertas de calidad, NO un
> cronograma. Una feature avanza solo cuando la anterior está en COMPLETED
> con verify verde. Las features 07, 08 y 09 pueden avanzar en paralelo a
> 04/05/06, pero las tres son requisito del go/no-go de producción.

## Features (numeración fija)

| # | Feature | Contenido | Se considera lista cuando |
|---|---|---|---|
| 00 | 00-bootstrap | Repo SDD, arnés (comandos, verify.sh, current-task.json, history.md), Docker dev (postgis/postgis pineada por digest, sin Redis), script init de roles/extensión, CI (mismo compose que dev), tarea humo de build Refine 5 + MUI 6.5.0 | Una tarea de prueba corre de punta a punta y verify pasa en CI |
| 01 | 01-core-tenancy | organizations (+config JSONB validada), roles sigot_app/sigot_migrate sin BYPASSRLS, ALTER DEFAULT PRIVILEGES, middleware RLS con SET LOCAL post-auth y falla cerrada, Manager por org, bitácora append-only con hash encadenado y REVOKE explícito, políticas RLS por tabla | Test de aislamiento (transactional_db, como sigot_app): org A ve sus filas (control positivo), org B cero, insert cruzado falla |
| 02 | 02-core-auth | Usuarios (email como login), JWT con refresh en cookie HttpOnly + blacklist en BD, invitación POR COMANDO (recorte del prototipo), 3 roles fijos (Admin/Editor/Visor) sin grupos finos | Login/refresh/logout con revocación funcionan y un Visor no puede escribir |
| 03 | 03-core-soporte | Campos cifrados Fernet, archivos con URL firmada (storage local intercambiable), catálogos bancos + geo SOLO Yucatán, genéricos mínimos (teléfono/correo/red) | Una CLABE cifrada se revela con registro en bitácora; una evidencia sube/descarga por URL firmada |
| 04 | 04-prensa-directorio | CRUD medios, folio MED-0001 por org, postura con historial, estatus, contactos, cuentas cifradas, archivar/eliminar definitivo | Los 126 medios se pueden capturar y consultar |
| 05 | 05-prensa-pagos | Obligaciones (mes vencido, alta con adeudo, monto propio por obligación, estado calculado nunca guardado), pagos multi-línea/multi-mes con evidencia, cuadre bloqueo/advertencia por org, anulación y corrección con historial | Se registra un pago de 3 meses con 2 líneas y cuadra |
| 06 | 06-prensa-reportes | Reportes con filtros (medio, mes, tipo, rubro, responsable, estado), exportación Excel/PDF/CSV, reporte de pagos con diferencia | Los filtros exportan correctamente |
| 07 | 07-hardening-seguridad | 2FA por correo (admins), invitación por enlace de un solo uso + SMTP, GeoIP de logins (últimos 20, MaxMind) en BD, presencia/latido en BD, rate limiting, headers de seguridad | Prerrequisito del go/no-go |
| 08 | 08-carga-datos | Catálogo geo NACIONAL INE + importación del Excel de medios (staging → dry-run → carga → reporte de rechazados), todo como sigot_app con SET LOCAL | Los 126 medios reales cargan validados por el Humano; geo nacional disponible |
| 09 | 09-infra-produccion | VPS, DISCO CIFRADO, Caddy + HTTPS, backups con restore verificado (incluye respaldo seguro de `.env.prod` y FERNET_KEYS), staging con datos sintéticos. `.env.prod` vive SOLO en el VPS (chmod 600, fuera del repo y del CI) | Puerta de producción operativa |
| 10 | 10-iteracion-2 | Tablero KPI, recordatorios (config + envío), carga masiva CSV con UI, QR, otras recurrencias, grupos finos de permisos, Redis SOLO si la cola de recordatorios lo exige | Por definir |

## Recorte del prototipo — deuda explícita con feature de reposición

| Recorte | Se repone en |
|---|---|
| Invitación por comando (sin correo) | 07 |
| Sin 2FA por correo | 07 |
| Geo solo Yucatán | 08 |
| Sin GeoIP ni presencia | 07 (en PostgreSQL) |
| Sin Redis | 10, solo si la cola lo exige |
| Sin grupos finos de permisos | 10 |
| Sin tablero KPI | 10 (resuelve contradicción del anexo) |
| Binarios de evidencia sin cifrado en reposo | 09 (disco cifrado del VPS); migración a MinIO/R2 después |

## Puerta de producción (go/no-go)

- [ ] verify.sh verde en CI, incluido el test de aislamiento RLS como sigot_app
- [ ] 07-hardening-seguridad completada (2FA, invitación por enlace, GeoIP, presencia)
- [ ] 08-carga-datos completada (geo nacional + Excel real con dry-run validado por el Humano)
- [ ] 09-infra-produccion completa (VPS con disco cifrado, HTTPS, backups con restore probado, staging)
- [ ] Checklist legal/fiscal firmado por el responsable externo (ver mission.md)

## Mejora continua del arnés

Una mejora de proceso nueva por feature: revisor automático en 01, tests de
casos de uso en 04. Al cerrar cada feature: subtareas de corrección, tokens
aproximados y tiempo propio en `progress/history.md`.

## Migraciones registradas

- **Django 6.2 LTS** (esperado abr-2027): migrar con holgura antes del EOL de
  5.2 (abr-2028). Se agenda al publicarse 6.2.
- **Digest de postgis/postgis**: solo se actualiza por decisión del Humano,
  registrada en history.md.
