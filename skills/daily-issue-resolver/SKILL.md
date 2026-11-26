---
name: daily-issue-resolver
disable-model-invocation: true
description: >-
  SOLO usar cuando el usuario o una scheduled task invoque explícitamente esta skill.
  Toma 1 issue pendiente del repositorio (priorizando por prioridad y excluyendo los que ya
  tienen el label ai-taken o PR abierta), lo marca con ai-taken y comenta modelo y threadId,
  crea un worktree aislado desde origin/master, implementa el fix, genera evidencia visual
  (PNG o video MP4 con agent-browser y ffmpeg subido a GitHub user-attachments para reproducción
  inline, con fallback a GitHub Gist), abre una Draft PR, ejecuta un ciclo de hasta 3 iteraciones
  con watch_pull_request, pr-review y pr-testing-qa para corregir bugs del alcance y dejar los
  casos ambiguos o fuera de alcance para revisión humana, y al salir del ciclo saca la PR de draft.
  Nunca activar de forma automática.
---

# Resolución autónoma de issues pendientes

Procedimiento para tomar 1 issue abierto del repositorio, resolverlo en un worktree aislado, abrir una Draft PR con evidencia verificable, iterar con revisión de código y QA funcional hasta estabilizar los cambios, y dejar la PR lista para revisión humana.

## 1. Obtener threadId y verificar issues pendientes

1. Llamar a `t3_thread_configure` sin `threadId` para obtener tu `threadId` de T3 Code y el modelo activo.
2. Listar los issues abiertos del repositorio usando `list_issues` con `state: "open"`, paginando si hay más páginas.
3. Descartar cualquier issue que ya tenga el label `ai-taken` o una PR abierta vinculada o referenciándolo. Usar `pull_request_list` con `state: "open"` si hay dudas.
4. Si no queda ningún issue pendiente elegible, terminar inmediatamente sin crear ramas, worktrees, comentarios ni PRs.

## 2. Seleccionar 1 issue por prioridad

Elegir exactamente 1 issue siguiendo este orden:

1. Label `Priority` o prefijo `[Alta]` en el título.
2. Prefijo `[Media]` en el título.
3. Prefijo `[Baja]` en el título.
4. Si ninguno tiene prioridad explícita, elegir el más accionable.

Leer el detalle completo con `read_issue` y vincularlo al thread actual con `link_issue`.

## 3. Reclamar el issue

1. Agregar el label `ai-taken` al issue:
   ```bash
   gh issue edit <N> --add-label "ai-taken"
   ```
   Si `gh` falla por autenticación, ejecutar `gh auth switch` y reintentar. Si vuelve a fallar, frenar e informar.
   Si el label `ai-taken` no existe en el repositorio, crearlo antes con:
   ```bash
   gh label create "ai-taken" --description "Issue tomado automáticamente por un agente de IA" --color "6366F1" --force
   ```
2. Dejar un comentario en el issue con `comment_on_issue` aclarando que el issue fue tomado automáticamente por una IA e incluyendo al pie la firma definida en la skill `agent-github-signature`.

## 4. Crear worktree aislado desde origin/master

Verificar si el thread ya está en un worktree con `t3_worktree_status`. Si todavía no está en un worktree para este issue, llamar a `t3_worktree_handoff` como última llamada del turno:

- `branch`: `fix/issue-<N>-<slug-corto>` en minúsculas, solo letras, números y guiones.
- `baseRef`: `origin/master` (o la rama base indicada por la task).
- `startFromOrigin`: `true`
- `runSetupScript`: `true`
- `continuationPrompt`: incluir el número de issue `<N>`, su resumen, el `threadId` y la instrucción de continuar desde el paso 5 de `/Users/bruno/.agents/skills/daily-issue-resolver/SKILL.md`.

Nunca hacer push a `master` ni a `main`.

## 5. Implementar la solución y validar

1. Leer y respetar las reglas del repositorio (`AGENTS.md`, `.agents/rules/*`) antes de editar código.
2. Implementar el fix de forma mínima, limpia y enfocada en el issue.
3. Ejecutar las validaciones del proyecto (por ejemplo `npm run check`, `npm run lint`, `npm run format:check` y tests relevantes).

## 6. Generar evidencia y subirla a GitHub

### Si el cambio es visible en la UI o el navegador

Seguir la skill `/Users/bruno/.agents/skills/pr-visual-evidence/SKILL.md` usando el servidor local del worktree (revisar `PORT` en `.env` o levantarlo si no está activo). Para arreglos, capturar siempre **antes y después** con los mismos datos, marcar el cambio con un **recuadro rojo** y mostrar las capturas **una debajo de la otra** en la PR junto con el resumen de los tests ejecutados que pasaron.

### Si el cambio es puramente backend o CLI

Adjuntar en la PR un resumen claro de los tests y comandos ejecutados que pasaron (por ejemplo `npm run check`, tests unitarios o `npm run tinker`).

## 7. Push y Draft PR

1. Commitear los cambios con un mensaje claro y hacer push de la rama:
   ```bash
   git push -u origin <rama>
   ```
2. Crear una PR en modo Draft contra `master` usando `pull_request_create` (`draft: true`, `base: "master"`) que incluya:
   - `Closes #<N>`
   - Resumen breve del problema y de la solución.
   - La evidencia visual o de tests (si se subió el MP4 vía `preview_*`, actualizar el cuerpo de la PR con `pull_request_update` tras obtener la URL de `user-attachments`).
   - La firma al pie definida en la skill `agent-github-signature`.
3. Si algo bloquea la resolución y no es posible completar el fix, dejar un comentario claro en el issue explicando el bloqueo, no tocar `master` y terminar.

## 8. Ciclo de revisión y QA (máximo 3 iteraciones)

Con la Draft PR publicada, ejecutar un bucle de validación de hasta **3 iteraciones**. Cada iteración corre `pr-review`, trata los hallazgos, corre `pr-testing-qa` y vuelve a tratar los hallazgos.

### 8.1 Escuchar cambios de la PR

Al iniciar la iteración 1, llamar a `watch_pull_request` sobre la PR con `until: "merged"` para recibir notificaciones ante nuevos comentarios, revisiones, checks o conflictos. El watch permanece activo tras cada despertar y cada push, así que no volver a llamarlo en las siguientes iteraciones.

### 8.2 Lanzar `pr-review` en un subagente

1. Lanzar un subagente (en el mismo workspace, sin modificar archivos) con la instrucción de leer y ejecutar `/Users/bruno/.agents/skills/pr-review/SKILL.md` sobre la PR actual (pasando el número o URL de la PR).
2. Finalizar el turno para esperar el resultado del subagente y los comentarios publicados en la PR.

### 8.3 Clasificar y tratar hallazgos de `pr-review`

Leer la conversación y el estado de la PR con `pull_request_read` usando `sections: ["summary", "checks", "conversation"]`. Ignorar hilos ya resueltos o ya marcados como pendientes para revisión humana en iteraciones anteriores.

Para cada hallazgo nuevo, aplicar uno de estos tres criterios:

- **Bug dentro del alcance pedido.** Corregirlo en el código, ejecutar las validaciones del proyecto, hacer commit y push a la rama de la PR, y responder y resolver el hilo con `pull_request_respond` (`resolved: true`).
- **Requiere más definición sobre cómo tratar el caso.** No adivinar el comportamiento. Responder en el hilo con `pull_request_respond` explicando qué definición falta y dejar el hilo abierto sin resolver para que lo revise un humano.
- **Feature creep o extensión del alcance.** No implementarlo. Responder en el hilo con `pull_request_respond` indicando que queda fuera del alcance del issue original y dejar el hilo abierto sin resolver para que lo revise un humano.

### 8.4 Lanzar `pr-testing-qa` en un subagente

1. Mantener activo `watch_pull_request` sobre la PR.
2. Si el cambio tiene interfaz web o UI testeable en navegador, verificar que el servidor local del worktree esté activo y lanzar un subagente con la instrucción de leer y ejecutar `/Users/bruno/.agents/skills/pr-testing-qa/SKILL.md` sobre la PR actual, pasándole el número o URL de la PR y la URL local donde corre la rama.
3. Si el cambio es puramente backend o CLI sin interfaz web, omitir este paso.
4. Finalizar el turno para esperar el reporte de QA en la PR.

### 8.5 Clasificar y tratar hallazgos de `pr-testing-qa`

Leer los nuevos comentarios publicados por el subagente de QA con `pull_request_read` (`sections: ["summary", "checks", "conversation"]`) y aplicar exactamente los mismos tres criterios del paso 8.3:

- Corregir los bugs dentro del alcance pedido, validar, commitear, pushear y responder confirmando el fix (marcando resuelto el hilo si corresponde).
- Dejar abiertos y comentados los casos que requieran más definición o representen feature creep para que los revise un humano.

### 8.6 Condición de continuación y salida del bucle

Volver al paso 8.2 para iniciar la siguiente iteración, salvo que se cumpla alguna de estas condiciones de salida:

1. Se completaron **3 iteraciones**.
2. En la iteración actual (`pr-review` y `pr-testing-qa`) no hubo hallazgos nuevos ni bugs pendientes por corregir ni nuevos puntos omitidos para revisión humana.
3. No hubo cambios de código en la iteración actual (por ejemplo, todos los comentarios existentes ya fueron dejados abiertos para revisión humana), por lo que repetir sobre el mismo commit no aportaría nuevos resultados.

### 8.7 Cambios pedidos por un humano

Si el usuario pide un cambio durante la ejecución de `daily-issue-resolver` o después de terminar el ciclo sobre la misma PR, implementar el cambio, correr las validaciones del proyecto, actualizar la evidencia visual si corresponde, hacer commit y push, y **reiniciar el bucle completo desde el paso 8.2** con el contador de iteraciones en 1 para pasar nuevamente por `pr-review` y `pr-testing-qa`. Si `watch_pull_request` ya se había detenido, volver a activarlo en el paso 8.1 antes de lanzar `pr-review`.

## 9. Sacar la PR de draft y finalizar

Al salir del bucle del paso 8:

1. Detener la escucha de la PR con `unwatch_pull_request`.
2. Sacar la PR del modo draft con `pull_request_update` (`ready: true`).
3. Si quedaron hilos abiertos para revisión humana por falta de definición o fuera de alcance, dejar un comentario breve en la PR con `pull_request_respond` listando esos puntos para que el revisor los identifique de inmediato.
