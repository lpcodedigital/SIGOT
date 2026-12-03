# Feature 01 — Core: Tenancy (multi-organización + bitácora)

## Objetivo

La garantía estructural del producto: aislamiento por organización con RLS
**falla cerrada**, bitácora append-only, y el modelo de organización con su
configuración por cliente. Sin esta feature no se escribe una sola tabla de
negocio.

## Alcance (in / out)

**In:**
- Modelo `Organization` (nombre, slug, `config` JSONB validada, activa).
- Modelo `User` MÍNIMO (custom, email como identificador, FK a Organization,
  campo `role` con 3 valores fijos: admin/editor/visor). Se crea aquí porque
  la FK de organización es requisito estructural del aislamiento; la
  autenticación llega en la feature 02 (decisión asentada 2026-12-02).
- Migración base de privilegios: `ALTER DEFAULT PRIVILEGES FOR ROLE
  sigot_migrate ... TO sigot_app` (ver plan §SQL).
- Patrón de políticas RLS por tabla (`ENABLE` + `FORCE` + política
  `USING`/`WITH CHECK` con `app.current_org_id`), aplicado a las tablas de
  esta feature y obligatorio para todas las futuras.
- `audit_log` append-only: `REVOKE UPDATE, DELETE` explícito para
  `sigot_app` (posterior a los default privileges), hash encadenado
  (`hash = sha256(prev_hash + payload)`), retención ≥ 2 años.
- Contexto de tenant: `SET LOCAL app.current_org_id` DESPUÉS de autenticar
  en DRF, dentro de la transacción del request (`ATOMIC_REQUESTS`). Si no hay
  contexto, las políticas devuelven cero filas (falla cerrada).
- Manager/QuerySet base filtrado por organización (defensa en profundidad).
- Test de aislamiento integrado a verify.sh (paso 2).

**Out:**
- Login/JWT/invitaciones (feature 02).
- Campos cifrados, archivos, catálogos, genéricos (feature 03).
- GeoIP, presencia, 2FA (feature 07).

## Criterios de aceptación

- CA-01: test de aislamiento con `pytest.mark.transactional_db` (datos
  confirmados) ejecutando como `sigot_app`:
  (a) control positivo: org A ve sus propias filas;
  (b) control negativo: org B ve cero filas;
  (c) insert cruzado (contexto A, `organization_id` de B) falla por WITH CHECK.
- CA-02: request autenticado sin contexto de tenant resuelto → las tablas de
  negocio devuelven cero filas (falla cerrada), no error 500 ni datos ajenos.
- CA-03: `audit_log` registra cada acción de la feature con hash encadenado;
  `UPDATE`/`DELETE` como `sigot_app` sobre `audit_log` → permission denied.
- CA-04: `organizations.config` rechaza JSON que no cumple el schema
  (validación en `clean()`).
- CA-05: toda tabla creada en la feature tiene política RLS; verify lo
  comprueba (query a `pg_policies`).

## Riesgos

| Riesgo | Mitigación |
|---|---|
| DRF autentica dentro de la vista, no en middleware | El contexto se fija en la vista base (tras `initial()`), dentro de `ATOMIC_REQUESTS` |
| Una tabla futura sin política rompe el aislamiento | Paso de verify que lista tablas de negocio sin política RLS y falla |
| El hash encadenado se rompe por inserción concurrente | Secuencia por organización + lock de fila al insertar (ver plan) |
