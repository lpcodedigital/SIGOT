# Plan técnico — 01-core-tenancy

> Contratos y decisiones. El Trabajador implementa; no hay código verbatim.

## Roles de BD (ya aprovisionados por `infra/db/init/010-roles.sql`, feature 00)

- `sigot_app`: LOGIN; sin SUPERUSER, sin CREATEDB, sin BYPASSRLS. Runtime de
  la app, semillas, fixtures e importaciones (siempre con `SET LOCAL`).
- `sigot_migrate`: LOGIN + CREATEDB; sin BYPASSRLS. SOLO DDL (migraciones) y
  creación de la BD de pruebas.
- `DATABASES['default']` conecta como `sigot_app`. En settings de test:
  `TEST: {'USER': 'sigot_migrate'}` para la creación de la test DB (la BD de
  test hereda PostGIS de `template1`; las migraciones de Django NO crean
  extensiones).

## SQL de la migración base (RunSQL, DDL puro, lo ejecuta sigot_migrate)

Contrato:
- `ALTER DEFAULT PRIVILEGES FOR ROLE sigot_migrate GRANT SELECT, INSERT,
  UPDATE, DELETE ON TABLES TO sigot_app;` y lo equivalente para
  `USAGE, SELECT ON SEQUENCES`.
- **GRANT retroactivo (añadido 2026-12-03):** los default privileges solo
  aplican a objetos creados DESPUÉS; la migración 0002 incluye además
  `GRANT` explícito sobre las tablas/secuencias ya creadas por 0001, o
  `sigot_app` quedaría sin acceso a ellas. Decisión del Humano (2026-12-03).
- Plantilla de política por tabla de negocio (cada migración que cree tabla
  de negocio la incluye):
  `ENABLE ROW LEVEL SECURITY` + `FORCE ROW LEVEL SECURITY` +
  `CREATE POLICY org_isolation ON <tabla> USING (organization_id =
  NULLIF(current_setting('app.current_org_id', true), '')::uuid) WITH CHECK
  (organization_id = NULLIF(current_setting('app.current_org_id', true),
  '')::uuid);`
  Sin contexto → `current_setting(..., true)` devuelve NULL → cero filas.
- En la migración que crea `audit_log`, DESPUÉS de `CreateModel`:
  `REVOKE UPDATE, DELETE ON core_audit_log FROM sigot_app;`

## Modelos (app `core`)

- `Organization`: id (UUID), nombre, slug único, `config` JSONB con default
  `{}`, activa, timestamps. `clean()` valida el schema de config
  (clave `regla_cuadre: "bloqueo"|"advertencia"`, `estado_parcial: bool`;
  desconocidas → error).
- `User` (custom, `AbstractBaseUser` + `PermissionsMixin`): email
  `USERNAME_FIELD` (único), organization FK (`PROTECT`), `role` choices
  (admin/editor/visor), is_active. Sin endpoints de auth todavía.
- `AuditLog`: organization FK, user FK (nullable), acción, entidad,
  entity_id, payload JSONB, ip, created_at, `prev_hash`, `hash`.
  Inserción con lock de la última fila de la org (`SELECT ... FOR UPDATE`)
  para mantener la cadena bajo concurrencia. API interna
  `audit.log(accion, entidad, ...)` — único punto de escritura.

## Contexto de tenant (falla cerrada)

- `ATOMIC_REQUESTS = True` en la conexión por defecto.
- Vista base DRF propia (`TenantAPIView`): después de `super().initial()`,
  si `request.user` está autenticado → `SET LOCAL app.current_org_id` con su
  organización; si la vista es de negocio y no hay usuario/organización →
  403. Los catálogos compartidos no requieren contexto.
- `OrganizationManager` (defensa en profundidad): filtra por
  `organization_id` del thread-local que fija la vista base. El Admin de
  Django opera con el mismo manager.

## Test de aislamiento (contrato)

`backend/tests/test_rls_isolation.py` con `pytest.mark.transactional_db`:
datos confirmados para org A y org B (insertados con `SET LOCAL` por org);
segunda conexión como `sigot_app`; los tres controles de CA-01. Se integra
como paso de verify.sh (sección pytest).

## Paso nuevo de verify.sh (se añade en esta feature)

6. **Cobertura RLS**: query a `pg_policies` — toda tabla de apps de negocio
   debe tener política `org_isolation`; si falta alguna, verify falla.
