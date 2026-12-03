---
description: Inicia la tarea activa del feature en curso
---

# /start-task

1. Lee `progress/current-task.json` y localiza feature y tarea activa.
2. Lee el bloque de esa tarea en el `task.md` apuntado por el puntero `task`.
3. Valida:
   - La tarea está en estado `TODO`.
   - La feature anterior está cerrada (regla de bloqueo, AGENTS.md ley 11).
4. Actualiza `progress/current-task.json`: `estado: "IN_PROGRESS"`, copia los
   `allowed_files` de la tarea al puntero `allowed_files`.
5. Marca la tarea como `- [ ] IN_PROGRESS` en el `task.md` correspondiente.
6. Responde con un resumen breve: objetivo de la tarea, archivos permitidos,
   gate (`auto`/`humano`) y pasos de verify que aplican.

Prohibido: tocar archivos fuera de `allowed_files`, modificar `spec/`,
hacer commits.
