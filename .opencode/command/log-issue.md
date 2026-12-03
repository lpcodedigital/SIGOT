---
description: Registra un hallazgo sin cambiar la tarea activa
---

# /log-issue

1. Lee `progress/current-task.json` para conocer feature y tarea activas.
2. Añade a `progress/history.md` (append-only) una entrada:
   ```
   ## YYYY-MM-DD — ISSUE (<feature> <TASK-NN>)
   - Hallazgo: <descripción>
   - Impacto: <bloquea tarea | riesgo futuro | deuda>
   - Propuesta: <acción sugerida>
   - Estado: pendiente de decisión del Humano
   ```
3. NO cambies el estado de la tarea, NO toques `spec/` ni código.
4. Si el hallazgo bloquea la tarea activa, dilo explícitamente al Humano.
