# Plan técnico — 03-core-soporte

> Contratos y decisiones. El Trabajador implementa.

## Cifrado (`core/fields.py`)

- `EncryptedTextField(CharField)`: cifra con `cryptography.fernet.MultiFernet`
  al persistir, descifra al leer. Llaves desde `FERNET_KEYS` (lista separada
  por comas; la primera cifra, todas descifran → rotación sin downtime).
- Valor cifrado en BD con prefijo `enc:v1:` (versionado de esquema de cifrado).
- Enmascarado: el serializer expone `**************` + últimos 4 por defecto.
- Revelado: `POST /api/v1/reveal` {entidad, id, campo} → permiso
  `can_reveal` (admin/editor por ahora) → valor completo + `audit_log`
  (quién, qué campo, de qué registro, IP).

## Archivos (`core/files/`)

- Modelo `StoredFile`: org FK, path relativo, nombre original, mime, tamaño,
  sha256, subido_por FK, created_at. Política RLS estándar.
- Interfaz `FileStorage` (métodos: `save`, `open`, `delete`, `signed_url`).
  Implementación `LocalFileStorage` (raíz desde settings, fuera de
  STATIC/MEDIA públicos). La migración futura a MinIO/R2 = nueva
  implementación de la interfaz, cero cambios en consumidores.
- URL firmada: `GET /api/v1/files/{id}/download?exp=...&sig=...` donde
  `sig = HMAC(secret, file_id + org_id + exp)`; exp ≤ 5 min; verifica firma Y
  pertenencia a la org del contexto (doble control).
- Validación en subida: PDF/JPG/PNG, ≤ 5 MB; imágenes se recomprimen con
  Pillow (máx 1920 px lado mayor, calidad 80) antes de guardar.

## Catálogos compartidos (app `catalogos`)

- `Banco` (clave SPEI, nombre, activo). `GeoEstado`, `GeoMunicipio`,
  `GeoLocalidad` con claves INE (CVEGEO). Sin `organization_id`; política RLS
  de solo lectura o tabla sin RLS + permiso de solo lectura para `sigot_app`
  (decisión: sin RLS, GRANT SELECT solamente).
- Carga inicial: comando `seed_catalogos` con datos de Yucatán (estados,
  municipios, localidades) y catálogo de bancos SPEI. Fuentes de datos en
  `backend/apps/catalogos/data/` (archivos de semilla, no del Excel real).

## Genéricos (app `genericos`)

- `Telefono`: owner (content_type+object_id), org FK, codigo_pais (default
  +52), numero, tipo (casa/celular), proveedor, whatsapp (bool), activo,
  principal.
- `Correo`: owner, org FK, usuario, dominio (lista común: gmail, hotmail,
  outlook, yahoo, otro), dominio_otro (nullable), activo, principal.
- `RedSocial`: owner, org FK, tipo (facebook, instagram, x, tiktok, youtube,
  sitio_web, otra), url_o_usuario, principal.
- Constraint: un solo `principal=True` por (owner, tipo de módulo).
- Serializers/viewsets genéricos reutilizables por cualquier módulo dueño.
