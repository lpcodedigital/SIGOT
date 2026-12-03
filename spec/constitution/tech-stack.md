# Tech Stack — lista cerrada de dependencias

REGLA: ninguna dependencia entra al proyecto sin registrarse aquí primero,
con versión exacta pineada (prohibido ".x" o rangos en manifiestos). Este
archivo es la única fuente de verdad de versiones (constitución, principio 7).
Verificado contra PyPI / npm / Docker Hub / endoflife.date el 02-dic-2026.

## Backend (Python)

| Dependencia | Versión pineada | Propósito |
|---|---|---|
| python | 3.14.10 | Línea con soporte completo hasta oct-2027 (3.13 ya solo recibe parches de seguridad). Wheels cp314 verificados para pillow 13.0.0, psycopg-binary 3.3.9 y cryptography 51.0.0. Django 5.2 soporta 3.14 desde 5.2.8. Respaldo documentado: 3.13.18 si la tarea humo detecta incompatibilidad |
| django | 5.2.19 | framework LTS, soporte hasta abr-2028 (~16 meses) |
| djangorestframework | 3.18.3 | API REST |
| djangorestframework-simplejwt | 5.5.1 | JWT; refresh en cookie HttpOnly + blacklist en BD |
| psycopg[binary] | 3.3.9 | driver PostgreSQL (control de SET LOCAL) |
| django-environ | 0.14.0 | configuración por entorno |
| django-filter | 26.2 | filtros para el dataProvider |
| drf-spectacular | 0.30.0 | OpenAPI |
| cryptography | 51.0.0 | Fernet/MultiFernet para CLABE y tarjeta |
| pillow | 13.0.0 | compresión de evidencia fotográfica |
| openpyxl | 3.1.5 | Excel import/export (SIN pandas) |
| gunicorn | 27.0.1 | servidor prod |

### Dev/test backend

| Dependencia | Versión pineada |
|---|---|
| pytest | 9.2.0 |
| pytest-django | 4.14.0 |
| factory-boy | 3.3.3 |
| ruff | 0.17.6 |

### Herramientas de desarrollo (pineadas)

| Herramienta | Versión | Propósito |
|---|---|---|
| uv | 0.13.12 | gestor de paquetes y lockfile de Python (uv.lock; sustituye pip+requirements) |

## Frontend (Node)

| Dependencia | Versión pineada | Propósito |
|---|---|---|
| node | 26.14.0 | LTS vigente desde oct-2026, EOL abr-2029. Respaldo documentado: 24.23.0 (EOL abr-2028) |
| react / react-dom | 19.3.1 | UI |
| vite | 8.4.1 | build |
| typescript | 5.9.3 | typescript-eslint exige <6.1.0; TS 7.0.2 (rewrite nativo) NO se adopta |
| @refinedev/core | 5.0.12 | meta-framework CRUD |
| @refinedev/mui | 8.0.2 | peers exigidos: @mui/material ^6.1.7, @mui/lab ^6.0.0-beta.14, @mui/x-data-grid ^8.24.0 |
| @refinedev/react-hook-form | 5.0.4 | formularios Refine |
| @refinedev/react-router | 2.0.4 | exige react-router ^7.0.2 |
| @tanstack/react-query | 5.108.4 | peer de @refinedev/core |
| @mui/material | 6.5.0 | línea base 6.x (exigida por @refinedev/mui 8.0.2); NO 9.x |
| @mui/lab | 6.0.1-beta.36 | requerido por @refinedev/mui (única línea 6.x) |
| @mui/x-data-grid | 8.29.6 | requerido por @refinedev/mui |
| @emotion/react | 11.14.0 | peer de MUI 6 |
| @emotion/styled | 11.14.1 | peer de MUI 6 |
| react-router | 7.18.7 | línea 7 (react-router 8.x NO compatible con @refinedev/react-router); react-router-dom NO se usa |
| axios | 1.22.0 | dataProvider propio contra DRF |
| react-hook-form | 7.92.0 | peer de @refinedev/react-hook-form |
| dayjs | 1.11.23 | fechas |

### Dev frontend

| Dependencia | Versión pineada | Propósito |
|---|---|---|
| @types/react | 19.3.3 | tipos |
| @types/react-dom | 19.3.0 | tipos |
| @types/node | 26.6.11 | tipos Node (pareja de Node 26) |
| @vitejs/plugin-react | 6.3.1 | plugin Vite (sus peers oxc/rolldown/babel son OPCIONALES: no se instalan) |
| eslint | 10.16.0 | lint |
| @eslint/js | 10.0.1 | configs base ESLint 10 |
| typescript-eslint | 8.74.0 | lint TS (exige typescript <6.1.0) |
| eslint-plugin-react-hooks | 7.1.1 | reglas de hooks |
| globals | 17.15.0 | globals para flat config |
| prettier | 3.10.1 | formato |
| vitest | 5.1.2 | tests |

## Infraestructura

| Pieza | Versión | Propósito |
|---|---|---|
| postgis/postgis | 17-3.5@sha256:01a6a70e41e6c4467c8f55f6063555ed72db2d6662cd0d571040d42eadaeb6f6 | PostgreSQL 17.12 + PostGIS 3.5. Pin por digest (la etiqueta 17-3.5 es flotante; el digest solo se actualiza por decisión del Humano, registrada en history.md) |
| caddy | 2.11.9 | HTTPS automático en VPS |
| docker compose | v2 | mismo stack dev y prod |
| GitHub Actions | — | CI: verify.sh completo |

## Chequeo de deriva de dependencias (verify.sh, paso 5)

Compara ÚNICAMENTE las dependencias DIRECTAS declaradas en los manifiestos
(pyproject.toml + package.json dependencies/devDependencies) contra esta
tabla. Las dependencias transitivas NO se auditan (las congela el lockfile:
uv.lock y package-lock.json). Toda discrepancia bloquea verify y solo la
resuelve el Orquestador actualizando este archivo.

## Decisiones registradas (alternativas consideradas)

- **Python 3.14.10** sobre 3.13: 3.13 entró a fase de solo-seguridad
  (oct-2026); 3.14 tiene soporte completo hasta oct-2027 y EOL oct-2030.
  Wheels cp314 verificados en las tres dependencias binarias.
- **Django 5.2.19 LTS** sobre 6.1: soporte hasta abr-2028 (~16 meses).
  REGISTRADO: migrar a **Django 6.2 LTS** (esperado abr-2027) con holgura
  antes del EOL de 5.2; tarea de roadmap al aparecer 6.2.
- **MUI 6.5.0 como línea base**: exigida por los peers de @refinedev/mui
  8.0.2. No se evalúa MUI 9 en ninguna tarea; el respaldo NO es MUI 7.
- **Node 26.14.0 LTS**: LTS vigente; Node 22 vence abr-2027 (descartado).
- **JWT con refresh en cookie HttpOnly + blacklist en PostgreSQL**:
  la futura app móvil consume la misma API; sin Redis, la blacklist vive
  en tabla (volumen trivial con ~10 usuarios).
- **Fernet en aplicación** sobre pgcrypto: enmascarado y rotación desde Django.
- **openpyxl 3.1.5 directo, sin pandas**.
- **Sin Redis en v1**: blacklist, presencia y GeoIP-logins sobre PostgreSQL;
  Redis entra en iteración 2 solo si la cola de recordatorios lo requiere.
- **Jerarquía futura (identidad)**: preselección ltree sobre closure table y
  CTE recursivas; decisión final con spike medido en esa fase.
