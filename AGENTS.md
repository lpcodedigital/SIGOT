# AGENTS.md — SIGOT

Reglas del proceso de desarrollo agéntico. La constitución del producto vive en
`spec/constitution/` (mission, roadmap, tech-stack); este archivo gobierna
**cómo se trabaja**.

## Roles

| Rol | Quién | Responsabilidad |
|---|---|---|
| **Humano** | El dueño del proyecto | Aprueba specs, aprueba tareas `gate: humano`, autoriza dependencias, recibe veredictos de auditoría, decide go/no-go. Sus decisiones se asientan fechadas en el documento correspondiente |
| **Orquestador** | Agente planner (sesión de planeación) | Escribe y mantiene `spec/` y `AGENTS.md`. NUNCA escribe código de producto |
| **Trabajador** | Agente worker (sesión limpia por tarea) | Implementa UNA tarea, solo dentro de `allowed_files`, corre verify antes de entregar |
| **Revisor** | Agente en sesión aparte (solo lectura) | Ejecuta la auditoría de cierre de feature con checklist mecánico; entrega veredicto verde o hallazgos. NUNCA modifica código |

## Leyes absolutas

1. `spec/` y `AGENTS.md` son propiedad del Orquestador. El Trabajador jamás los
   modifica; si detecta un problema en un spec, lo reporta con `/log-issue`.
2. El Trabajador solo toca los `allowed_files` de su tarea activa. Nada más.
3. `scripts/verify.sh` es la ÚNICA puerta de calidad. Todo gate (lint, tests,
   build, bans, deriva de dependencias, aislamiento RLS) es un paso de verify;
   nadie corre greps ni chequeos "a mano".
4. Máquina de estados de tarea: `TODO → IN_PROGRESS → READY_FOR_REVIEW →
   COMPLETED`. Antes de `READY_FOR_REVIEW` el Trabajador corre verify y se
   autocorrige, con tope de 3 intentos.
5. **Gates por riesgo.** Cada tarea se clasifica al escribirse en `task.md`:
   - `gate: auto` — si verify está verde, `/close-task` la completa sin
     detenerse y encadena la siguiente.
   - `gate: humano` — se detiene en `READY_FOR_REVIEW` hasta aprobación
     explícita del Humano. Son gate humano: migraciones/DDL, RLS, auth,
     lógica de pagos, cambios de dependencias o configuración, infra.
6. Cero commits, push ni mutaciones de git por agentes. El Humano (o quien él
   designe) versiona.
7. DEV y staging solo con datos sintéticos (misión, principio 4).
8. Toda decisión del Humano se asienta **fechada** en el documento que rige.
   Los specs se reescriben marcando `**supersede**` lo que reemplazan; nunca
   se esconde un cambio.
9. `progress/history.md` es append-only (solo crece hacia abajo).
   `progress/current-task.json` guarda SOLO punteros; la narrativa y la
   evidencia van en history.md (la genera `/close-task` con plantilla).
10. Dependencias: solo las pineadas en `spec/constitution/tech-stack.md`.
    Agregar una requiere decisión del Humano y actualización previa de ese
    archivo por el Orquestador.
11. Regla de bloqueo entre features: el Orquestador no genera el `plan.md` de
    la feature siguiente si la anterior no está cerrada (auditoría verde +
    aprobación del Humano).
12. Una mejora de proceso nueva por feature, medida (tokens aproximados y
    tiempo) y anotada en history.md al cierre.

## Ciclo de una tarea

```
/start-task  →  lee current-task.json + task.md, valida allowed_files,
                pone la tarea en IN_PROGRESS
Trabajador   →  implementa SOLO en allowed_files, corre verify.sh,
                se autocorrige (tope 3 intentos)
/close-task  →  verify verde → genera entrada de history.md con plantilla,
                marca checkbox en task.md, actualiza current-task.json
             →  gate auto: avanza a la siguiente tarea
             →  gate humano: READY_FOR_REVIEW y SE DETIENE
/log-issue   →  registra hallazgo en history.md sin cambiar la tarea activa
```

## Cierre de una feature

La última tarea de cada feature es una **auditoría de solo lectura** ejecutada
por el Revisor (sesión aparte): verify completo, diff acotado a los
allowed_files acumulados de la feature, cero deps/config no autorizados, y
checklist de criterios de aceptación del spec. El Humano recibe solo el
veredicto: verde o hallazgos.

## Estructura del repo

```
sigot/
├── AGENTS.md                  # este archivo
├── spec/
│   ├── constitution/          # mission.md, roadmap.md, tech-stack.md
│   └── features/<NN-nombre>/  # spec.md, plan.md, task.md por feature
├── progress/
│   ├── current-task.json      # SOLO punteros
│   └── history.md             # narrativa append-only
├── scripts/verify.sh          # puerta única de calidad
├── .opencode/command/         # start-task, close-task, log-issue
├── backend/                   # Django 5.2 LTS + DRF (monolito modular)
├── frontend/                  # React 19 + Vite + Refine 5 + MUI 6
└── infra/                     # docker-compose, init de BD, Caddy, backups
```
