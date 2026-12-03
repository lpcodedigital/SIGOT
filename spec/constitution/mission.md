# SIGOT — Misión

SIGOT (Sistema Integral de Gestión y Organización Territorial) es un sistema de
estructura territorial para precampañas y campañas políticas. El primer módulo es
**Prensa**: directorio de medios de comunicación con control de pagos mensuales y
evidencia.

## Principios rectores (no negociables)

1. **Multi-organización desde el diseño.** Toda tabla de negocio lleva
   `organization_id` con Row-Level Security forzado en PostgreSQL
   (`ENABLE` + `FORCE ROW LEVEL SECURITY`). El contexto se inyecta con
   `SET LOCAL app.current_org_id` DESPUÉS de autenticar en DRF, dentro de la
   transacción del request. Si el contexto no puede establecerse, la política
   evalúa NULL y la consulta devuelve CERO filas: el sistema FALLA CERRADO.
   Excepción: catálogos compartidos (geografía INE, bancos), solo lectura.

2. **Sin BYPASSRLS en ningún rol.** Existen exactamente dos roles de aplicación:
   - `sigot_migrate`: LOGIN + CREATEDB (para crear la BD de pruebas). Ejecuta
     SOLO DDL (migraciones). Jamás toca datos.
   - `sigot_app`: LOGIN, sin CREATEDB, sin SUPERUSER. Ejecuta TODA operación de
     datos: runtime de la app, semillas, fixtures de pruebas e importaciones,
     siempre declarando su organización con `SET LOCAL`.
   Los privilegios se heredan por `ALTER DEFAULT PRIVILEGES FOR ROLE
   sigot_migrate ... TO sigot_app`; sobre `audit_log` se aplica además un
   `REVOKE UPDATE, DELETE` explícito DESPUÉS de esos permisos. Un Manager/
   QuerySet base filtrado por organización mantiene limpios el ORM y el Admin
   (defensa en profundidad; RLS es la garantía final).

3. **Datos sensibles protegidos.** CLABE y tarjeta cifradas en aplicación
   (Fernet, MultiFernet para rotación). Bitácora de auditoría append-only
   (sin UPDATE/DELETE para el rol de la app, hash encadenado, retención
   ≥ 2 años). Archivos solo por URL firmada de corta vida.

4. **DEV y staging solo con datos sintéticos.** Jamás datos reales fuera de
   producción.

5. **Configurable sin tocar el núcleo.** Reglas de negocio variables (cuadre
   bloqueo/advertencia, estado parcial, catálogos) viven en
   `organizations.config`, nunca en ramas de código por cliente.

6. **Monolito modular.** Apps de Django con dependencias unidireccionales
   hacia `core`; nada cierra la puerta a: app móvil nativa, offline, PostGIS,
   jerarquía cambiante (preselección ltree, decisión con spike), carga masiva
   con staging, mensajería.

7. **Un solo dato, un solo lugar.** Versiones en `tech-stack.md`, fases en
   `roadmap.md`, reglas en este archivo o en el spec del feature. El worker
   no modifica `spec/` ni `AGENTS.md` (propiedad del planner).

## No-objetivos de la v1 de Prensa

- Aprobación de pagos, facturación/CFDI/IVA/retenciones.
- Vínculo medios ↔ territorio.
- Recordatorios (config y envío), tablero KPI, carga masiva con UI, QR,
  grupos finos de permisos → iteración 2 (feature 10).
- Módulo de consentimiento de datos personales (validación legal externa).

## Validación legal/fiscal (externa al desarrollo)

Checklist a firmar ANTES del go/no-go de producción (detalle en roadmap.md):
fiscalización electoral (INE/TEPJF), tratamiento fiscal de pagos (SAT),
aviso de privacidad (LFPDPPP), licencia GeoLite2, disco del VPS cifrado.
