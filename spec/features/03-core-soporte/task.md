# Tareas — 03-core-soporte

## TASK-01 — Campo cifrado + revelado auditado
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (seguridad)
- allowed_files: ["backend/apps/core/", "backend/config/", "backend/tests/", ".env.example"]
- Entregable: `EncryptedTextField` con MultiFernet y prefijo `enc:v1:`;
  `FERNET_KEYS` desde entorno (documentada en `.env.example`, sin valor
  real); endpoint de revelado con permiso y registro en `audit_log`; tests de
  CA-01 (incluye verificación SQL de que el valor en BD está cifrado).
- Verify: pytest.

## TASK-02 — StoredFile + storage local + URL firmada
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (seguridad)
- allowed_files: ["backend/apps/core/", "backend/config/", "backend/tests/"]
- Entregable: modelo `StoredFile` con RLS, interfaz `FileStorage` +
  `LocalFileStorage`, endpoints de subida (con validación y compresión
  Pillow) y descarga firmada (HMAC ≤ 5 min + doble control de org); tests de
  CA-02 (expiración, firma inválida, org cruzada).
- Verify: pytest.

## TASK-03 — Catálogos compartidos + semillas
- [x] Estado: COMPLETED (2026-12-04)
- Gate: auto
- allowed_files: ["backend/apps/catalogos/", "backend/config/", "backend/tests/"]
  (**supersede** 2026-12-04: la lista original omitía `backend/config/`;
  corrección del Orquestador — sin él no se puede registrar la app en
  `INSTALLED_APPS` ni montar rutas, mismo patrón que TASK-01/02).
- Entregable: modelos `Banco`, `GeoEstado`, `GeoMunicipio`, `GeoLocalidad`
  (GRANT SELECT a sigot_app, sin RLS); comando `seed_catalogos` con Yucatán
  completo + bancos SPEI; endpoints de solo lectura; tests de CA-03.
- Verify: pytest.

## TASK-04 — Genéricos (teléfono, correo, red)
- [x] Estado: COMPLETED (2026-12-04)
- Gate: auto
- allowed_files: ["backend/apps/genericos/", "backend/config/", "backend/tests/"]
  (**supersede** 2026-12-04: la lista original omitía `backend/config/`;
  corrección del Orquestador — sin él no se puede registrar la app en
  `INSTALLED_APPS` ni montar rutas, mismo patrón que TASK-01/02/03).
- Entregable: los tres modelos con owner polimórfico, RLS y constraint de
  `principal` único; serializers/viewsets genéricos; registro de
  `apps.genericos` en `INSTALLED_APPS` y router montado en `urls.py`; tests
  de CA-04.
- Verify: pytest (incluye paso 6 RLS).

## TASK-05 — Auditoría de cierre (Revisor, solo lectura)
- [x] Estado: COMPLETED (aprobada por el Humano 2026-12-04)
- Gate: humano (cierre de feature)
- allowed_files: []
- Entregable: verify completo; diff acotado; cero deps/config no autorizados;
  checklist CA-01…CA-05; veredicto.
- Verify: veredicto del Revisor + aprobación del Humano.

## Cierre de fase

- Métricas en history.md. Siguiente: 04-prensa-directorio.
