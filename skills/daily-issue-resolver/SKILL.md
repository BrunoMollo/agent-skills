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
2. Dejar un comentario en el issue con `comment_on_issue` aclarando:
   - Que el issue fue tomado automáticamente por una IA.
   - El modelo en uso (por defecto `Gemini 4 Neon (Medium)`, o el modelo activo reportado por `t3_thread_configure`).
   - El T3 Code Thread ID (`<threadId>`).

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

1. Usar el servidor local del worktree. Revisar `PORT` en `.env`, o levantarlo si no está activo.
2. Usar `agent-browser` para verificar el comportamiento corregido y capturar evidencia:
   - Screenshot `.png` para correcciones visuales estáticas.
   - Video `.mp4` pausado y claro para flujos interactivos (preferido sobre GIF): grabar siempre con `--cursor` (`agent-browser record start /tmp/evidencia.mp4 --cursor`), llenar inputs de forma natural con `agent-browser type <selector> --clear --delay 75 "<texto>"` (en lugar de `fill`), e incluir pausas explícitas (`agent-browser wait 700` hasta `2500`) entre pasos y en el estado clave.
   - Re-codificar con `ffmpeg` a H.264 compatible web (`libx264`, `yuv420p`, `-movflags +faststart`) verificando que pese menos de 10 MB (límite de GitHub). Si supera 10 MB, bajar la resolución en pasos de 720p, 540p, 480p y hasta 360p, o ajustar `-crf` hasta entrar debajo de 10 MB:
     ```bash
     ffmpeg -y -i /tmp/evidencia.mp4 \
       -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow -movflags +faststart \
       /tmp/evidencia-web.mp4
     # Si supera 10 MB, re-codificar escalando (por ejemplo -vf "scale=-2:480" o hasta -vf "scale=-2:360" con -crf 28)
     ```
   - Cerrar siempre el navegador con `agent-browser close` al terminar.
3. Subir el video `.mp4` para reproducción inline nativa en GitHub (`user-attachments`) usando el navegador integrado de T3 Code (`preview_*` con `profileId: "default"` si el usuario tiene sesión iniciada en GitHub):
   1. Abrir la PR (una vez creada en el paso 7) con `preview_open` usando `profileId: "default"`.
   2. Usar `preview_snapshot` para localizar el `<input type="file">` del editor de la PR o la caja de comentario y subir `/tmp/evidencia.mp4` con `preview_act` (`action: "upload"`).
   3. Esperar a que GitHub inyecte la URL `https://github.com/user-attachments/assets/<uuid>` y copiarla en el cuerpo de la PR en una línea propia para que GitHub muestre el reproductor nativo.
   4. Cerrar la pestaña abierta con `t3_preview_close`.
4. Si `preview_*` no está disponible, no hay sesión iniciada en GitHub o se trata de screenshots `.png`, subir la evidencia a un GitHub Gist secreto vía git. Nunca usar rutas locales en la PR. Para videos `.mp4` en este fallback, generar una miniatura PNG (`ffmpeg -y -ss 00:00:03 -i /tmp/evidencia.mp4 -frames:v 1 /tmp/poster.png`) y enlazarla al `.mp4`:
   ```bash
   GIST_URL=$(printf "Evidencia issue #<N>\n" | gh gist create -f README.md -d "Evidencia PR issue #<N>" -)
   GIST_ID=$(basename "$GIST_URL")
   GH_USER=$(gh api user -q .login)

   rm -rf "/tmp/gist-evidence-<N>"
   git -c credential.helper='!gh auth git-credential' clone "https://gist.github.com/${GIST_ID}.git" "/tmp/gist-evidence-<N>"
   cp "<ruta-evidencia>" "/tmp/gist-evidence-<N>/<archivo>"
   git -C "/tmp/gist-evidence-<N>" add .
   git -C "/tmp/gist-evidence-<N>" commit -m "Add evidence for issue #<N>"
   git -C "/tmp/gist-evidence-<N>" -c credential.helper='!gh auth git-credential' push
   rm -rf "/tmp/gist-evidence-<N>"
   ```
   - Para PNG: `![Evidencia](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/<archivo>.png)`
   - Para MP4 en fallback, mostrar la miniatura y **debajo** un link directo visible al video:
     ```markdown
     [![Preview del video](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/poster.png)](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/<archivo>.mp4)

     ▶️ **[Ver video (MP4)](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/<archivo>.mp4)**
     ```

### Si el cambio es puramente backend o CLI

Adjuntar en la PR la evidencia clara de los tests o comandos ejecutados (por ejemplo `npm run check`, tests unitarios o `npm run tinker`).

## 7. Push y Draft PR

1. Commitear los cambios con un mensaje claro y hacer push de la rama:
   ```bash
   git push -u origin <rama>
   ```
2. Crear una PR en modo Draft contra `master` usando `pull_request_create` (`draft: true`, `base: "master"`) que incluya:
   - `Closes #<N>`
   - Resumen breve del problema y de la solución.
   - La evidencia visual o de tests (si se subió el MP4 vía `preview_*`, actualizar el cuerpo de la PR con `pull_request_update` tras obtener la URL de `user-attachments`).
   - El T3 Code Thread ID: `<threadId>`.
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

## 9. Sacar la PR de draft y finalizar

Al salir del bucle del paso 8:

1. Detener la escucha de la PR con `unwatch_pull_request`.
2. Sacar la PR del modo draft con `pull_request_update` (`ready: true`).
3. Si quedaron hilos abiertos para revisión humana por falta de definición o fuera de alcance, dejar un comentario breve en la PR con `pull_request_respond` listando esos puntos para que el revisor los identifique de inmediato.
