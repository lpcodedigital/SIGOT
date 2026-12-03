# Feature 03 — Core: Soporte (cifrado, archivos, catálogos, genéricos)

## Objetivo

Los servicios compartidos que Prensa (y todo módulo futuro) consume: campos
cifrados con revelado auditado, almacenamiento de archivos con URL firmada,
catálogos base y los módulos genéricos de contacto.

## Alcance (in / out)

**In:**
- Campo cifrado Fernet (MultiFernet, llaves desde entorno) como tipo de
  campo reutilizable (`core/fields.py`): se guarda cifrado, nunca se loguea
  en claro. Rotación documentada (agregar llave nueva al frente).
- Endpoint de **revelado temporal**: devuelve el valor completo solo a roles
  con permiso, y CADA revelado escribe en `audit_log`.
- `StoredFile` (metadatos: org, nombre, mime, tamaño, sha256, subido_por) +
  interfaz `FileStorage` con backend **local** (disco) y **URL firmada**
  (HMAC, expira en 5 min). El binario nunca se sirve estático. La interfaz
  deja listo el reemplazo por MinIO/R2/NAS sin tocar el núcleo.
- Catálogos **compartidos** (sin RLS restrictivo, solo lectura para todos):
  `banco` (clave SPEI + nombre) y geografía INE: `geo_estado`,
  `geo_municipio`, `geo_localidad` — cargados SOLO para Yucatán en esta
  iteración (recorte aprobado; el nacional llega en la feature 08).
- Módulos genéricos org-scoped: `telefono`, `correo`, `red_social`, con
  dueño polimórfico (`content_type` + `object_id`), campo `principal` y
  reglas del anexo (código de área +52 por defecto, WhatsApp bool, dominio
  de correo de lista común u "otro", tipos de red del anexo).

**Out:**
- Subida de evidencia de pagos (feature 05, usa StoredFile).
- Geo nacional (08), envío de correo (07).

## Criterios de aceptación

- CA-01: una CLABE de prueba se guarda cifrada (verificable con SQL directo),
  se muestra enmascarada por defecto (`**************1234`) y el revelado
  devuelve el valor completo quedando registrado en `audit_log`.
- CA-02: subir y descargar un archivo por URL firmada; URL expirada o
  firmada con otra org → 403/410. Archivos de otra org inaccesibles (RLS +
  verificación de firma).
- CA-03: bancos y geo Yucatán consultables sin contexto de tenant
  (catálogos compartidos), y NO editables vía API.
- CA-04: teléfono/correo/red funcionan ligados a un dueño de prueba, con un
  solo `principal` por dueño (constraint).
- CA-05: todo lo anterior pasa por el paso 6 de verify (políticas RLS) donde
  aplique.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Pérdida de la llave Fernet = datos irrecuperables | Llave en entorno, documentada en `.env.example`; rotación con MultiFernet; backup de llaves es responsabilidad de 09 |
| GFK sin constraint a nivel SQL | Constraint en capa de aplicación + tests; decisión registrada (reutilización > FK dura) |
