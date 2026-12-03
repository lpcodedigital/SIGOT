# Bitácora de Progreso — SIGOT

> Append-only: solo crece hacia abajo. Las entradas de tarea las genera
> `/close-task` con plantilla; las decisiones del Humano van fechadas.

## 2026-12-02 — Fundacional (Orquestador)

- Constitución escrita y aprobada por el Humano: `spec/constitution/mission.md`,
  `roadmap.md` (features 00–10, sin cronograma: cadena de dependencias con
  puertas), `tech-stack.md` (dependencias pineadas, verificadas contra
  PyPI/npm/Docker Hub/endoflife el 02-dic-2026).
- Specs escritos: `00-bootstrap`, `01-core-tenancy`, `02-core-auth`,
  `03-core-soporte`, `04-prensa-directorio`, `05-prensa-pagos`
  (spec + plan + task cada uno). Features 06–10 se redactan por regla de
  bloqueo al cerrar las anteriores.
- **Decisiones del Humano (2026-12-02):** stack Django 5.2 LTS + DRF + React 19
  + Refine 5 + MUI 6.5.0; multi-tenant con RLS falla cerrada y SIN BYPASSRLS
  en ningún rol; refresh JWT en cookie HttpOnly con blacklist en BD; sin Redis
  en v1; geo solo Yucatán hasta feature 08; invitación por comando hasta
  feature 07; arnés con gates por riesgo (humano/auto) y auditoría de solo
  lectura por feature; plans sin código verbatim (contratos y decisiones).
- Estado: `00-bootstrap` lista para iniciar TASK-01.

## 2026-12-02 — Ajuste (Orquestador)

- **Decisión del Humano (2026-12-02):** el `.gitignore` es decisión de
  planeación, no de implementación. Lo escribió el Orquestador (cubre
  secretos, Python/uv, Node/Vite, uploads locales, dumps de BD, OS/editor).
- TASK-01 de `00-bootstrap` ajustada: ya no crea el `.gitignore`; queda como
  tarea de pura verificación del arnés (`allowed_files: []`).

## 2026-12-02 — Gestión de secretos (Orquestador)

- **Decisión del Humano (2026-12-02):** cero contraseñas/llaves hardcodeadas;
  todo acceso vive en variables de entorno, con `.env.dev` y `.env.prod`
  (ambos gitignored; solo se versiona `.env.example`).
- Ajustes aplicados: (1) `00-bootstrap/plan.md` incorpora el **catálogo de
  variables de entorno** como fuente única (toda variable nueva se registra
  ahí primero, mismo principio que tech-stack.md con dependencias); (2)
  regla explícita: compose lee secretos por `env_file`, prohibidos valores
  literales; (3) roadmap, feature 09: `.env.prod` vive solo en el VPS
  (chmod 600, fuera de repo y CI) y su respaldo seguro junto con FERNET_KEYS
  entra al checklist de backups.

## 2026-12-02 — Tooling de desarrollo (Orquestador)

- **Decisión del Humano (2026-12-02):** (1) `Makefile` en la raíz como chuleta
  de comandos (dev, down, init-db, verify, test, lint, migrate, shell, logs,
  seed, clean); es solo atajo — la puerta de calidad sigue siendo
  `scripts/verify.sh`. (2) Desarrollo 100% dockerizado: no se requiere Python
  ni Node en la máquina. (3) Python SIN virtualenv manual: las dependencias
  viven en la imagen; fuera de Docker, `uv sync` gestiona `.venv/` solo.
- Ajustes: `00-bootstrap/plan.md` (sección Makefile + reglas de tooling) y
  `00-bootstrap/task.md` (TASK-04 suma `Makefile` a sus allowed_files).
