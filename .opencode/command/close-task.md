---
description: Cierra la tarea activa si verify pasa
---

# /close-task

1. Lee `progress/current-task.json`. Debe haber una tarea en `IN_PROGRESS`.
2. Ejecuta `scripts/verify.sh`. Si falla: regresa la tarea a corrección
   (tope de 3 intentos de autocorrección antes de escalar al Humano).
3. Con verify verde:
   a. Añade a `progress/history.md` (append-only) una entrada con plantilla:
      ```
      ## YYYY-MM-DD — <feature> <TASK-NN> (<rol>)
      - Entregable: <qué quedó hecho, en 1-3 líneas>
      - Verify: <pasos ejecutados y resultado>
      - Archivos: <lista real de archivos tocados>
      - Desviaciones: <ninguna | descripción + autorización del Humano fechada>
      ```
   b. Marca el checkbox de la tarea en `task.md`.
   c. Verifica que los archivos tocados ⊆ `allowed_files`; si hay alguno
      fuera, NO cierres: repórtalo al Humano.
4. Lee el `gate` de la tarea en `task.md`:
   - `gate: auto` → marca la tarea COMPLETED, actualiza `current-task.json`:
     `tarea_activa` = la siguiente tarea en `TODO` del mismo `task.md`,
     `estado: "TODO"`, `allowed_files` de esa tarea. Avisa que puede
     iniciarse con `/start-task`. Si no quedan tareas en la feature, avisa
     que sigue la auditoría de cierre.
   - `gate: humano` → estado `READY_FOR_REVIEW` y DETENTE. Pide aprobación
     explícita del Humano. No inicies la siguiente tarea.
5. Si la tarea cerrada era la última de la feature (auditoría de cierre):
   anota en history.md las métricas de la feature (tokens aproximados,
   tiempo, subtareas de corrección) y la mejora de proceso aplicada.
