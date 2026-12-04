# Plan técnico — 02-core-auth

> Contratos y decisiones. El Trabajador implementa.

## Endpoints (contratos)

- `POST /api/v1/auth/login` {email, password} → 200 {access, user:{email,
  role, organization:{slug, nombre}}} + `Set-Cookie: refresh=...; HttpOnly;
  Secure; SameSite=Lax; Path=/api/v1/auth`.
- `POST /api/v1/auth/refresh` (lee cookie) → {access} + nueva cookie (rota).
- `POST /api/v1/auth/logout` → blacklist del refresh + borra cookie.
- `GET /api/v1/auth/me` → perfil + role + organización.
- `POST /api/v1/auth/register` {token, password} → alta por invitación.

## Decisiones

- simplejwt 5.5.1 con `ROTATE_REFRESH_TOKENS=True`,
  `BLACKLIST_AFTER_ROTATION=True`; access 15 min, refresh 7 días.
- El access viaja en header `Authorization: Bearer` (compatible con la futura
  app móvil, que guardará el refresh en almacenamiento seguro; la cookie es
  para el frontend web).
- Invitación: modelo `Invitation` (organization FK, email, token_hash,
  expires_at, used_at, created_by). Comando
  `python manage.py create_invitation --org <slug> --email <e> --role <r>`
  imprime el enlace/token una vez. Registro valida token (hash), caducidad y
  un solo uso; crea/activa el usuario en la org de la invitación.
- Permisos base en `core/permissions.py`: `IsAdmin`, `IsEditor`, `IsViewer`
  (SAFE_METHODS). Toda vista de negocio hereda de `TenantAPIView` + una de
  estas clases.
- Proxy de Vite en dev: `/api` → backend, para que la cookie SameSite=Lax
  funcione sin CORS.
- La tabla `token_blacklist_outstandingtoken` es de sistema (sin org); se le
  aplica RLS solo si se vuelve de negocio (no aplica).
- **2026-12-04 — Decisión del Humano (aprueba desviación de TASK-01):**
  `core_user` tiene RLS y el login ocurre sin contexto de tenant. Se autoriza
  (1) la política SELECT `user_auth_lookup` acotada a `app.auth_login_email`
  (fail-closed vía `NULLIF`; sin el setting → cero filas) y (2) el claim
  `org_id` firmado en access/refresh para restaurar `SET LOCAL` antes de que
  simplejwt cargue el usuario. **Supersede** la omisión del plan original, que
  no contemplaba el lookup de autenticación sobre tabla con RLS.
- **2026-12-04 — Decisión del Humano (aprueba desviación de TASK-02):**
  `core_invitation` nace con RLS forzado (`org_isolation`), pero el endpoint
  `register` y el comando `create_invitation` operan sin contexto de tenant al
  inicio. Se autorizan dos políticas SELECT acotadas y fail-closed vía
  `NULLIF`, análogas a `user_auth_lookup`: (1) `invitation_token_lookup` sobre
  `core_invitation`, gated por `app.invitation_token_hash`, para resolver el
  token en el registro; (2) `invitation_org_lookup` sobre `core_organization`,
  gated por `app.invitation_org_slug`, para que el comando resuelva `--org`
  bajo FORCE RLS. Ambos settings se limpian en `finally` tras cada lookup.
  **Supersede** la omisión del plan original, que no contemplaba estos lookups
  sin tenant sobre tablas con RLS.

## Frontend (auth mínima para poder probar)

- Página de login (MUI) + `authProvider` de Refine (login/logout/check/
  getIdentity) contra los endpoints; axios con `withCredentials`.
- Guard de rutas: sin sesión → login.
- Registro por enlace de invitación: página `/register?token=...`.
