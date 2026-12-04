# Feature 02 — Core: Auth (JWT + invitación + roles)

## Objetivo

Autenticación y autorización operativas sobre la base de tenancy: login con
JWT (access + refresh en cookie HttpOnly con blacklist), alta de usuarios por
comando de administración (recorte del prototipo) y los 3 roles fijos.

## Alcance (in / out)

**In:**
- Endpoints `/api/v1/auth/login|refresh|logout|me`.
- Access token corto en el body/Authorization; **refresh token en cookie
  HttpOnly + Secure + SameSite=Lax**; rotación de refresh con **blacklist en
  BD** (app `token_blacklist` de simplejwt; sin Redis).
- Comando de administración `create_invitation` (recorte aprobado del
  prototipo): genera token de un solo uso con caducidad (72 h), lo imprime en
  consola para entrega manual; endpoint de registro que consume el token,
  fija contraseña y activa al usuario. El envío por correo llega en la
  feature 07.
- Roles fijos `admin/editor/visor` (campo del User, feature 01) mapeados a
  clases de permiso DRF base: `IsAdmin`, `IsEditor`, `IsViewer` (visor =
  solo lectura). Grupos finos quedan en iteración 2.
- Historial de logins básico (usuario, IP, user-agent, timestamp) escrito en
  `audit_log`. GeoIP llega en la feature 07.

**Out:**
- 2FA por correo (07), presencia/latido (07), recuperación de contraseña por
  correo (07, junto con SMTP).

## Criterios de aceptación

- CA-01: login devuelve access + cookie de refresh; el refresh rota y el
  anterior queda en blacklist (reusarlo → 401).
- CA-02: logout revoca el refresh aunque el cliente borre la cookie.
- CA-03: un usuario con role `visor` recibe 403 en cualquier POST/PUT/DELETE
  de la API.
- CA-04: `create_invitation` genera token usable una sola vez; token usado o
  expirado → rechazado. El token se guarda HASHEADO, nunca en claro.
- CA-05: cada login (éxito y fallo) queda en `audit_log`.
  **supersede (2026-12-04, decisión del Humano):** se audita cada login de
  éxito y cada fallo **con email existente** en el sistema. Un intento con
  email desconocido no genera fila: `audit_log` es por tenant y no hay
  organización a la que atribuirla (RLS falla cerrado; escribirla exigiría
  relajar el aislamiento, rechazado).

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Cookie + SPA en mismo dominio | Caddy servirá ambos bajo un dominio (feature 09); en dev, proxy de Vite a /api |
| Blacklist sin Redis | Tabla de simplejwt; limpieza periódica con management command (cron del sistema) |
| Recorte de invitación por comando se vuelve permanente | Deuda registrada en roadmap; feature 07 la repone |
