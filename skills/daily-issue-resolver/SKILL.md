---
name: daily-issue-resolver
disable-model-invocation: true
description: >-
  SOLO usar cuando el usuario o una scheduled task invoque explícitamente esta skill.
  Toma 1 issue pendiente del repositorio (priorizando por prioridad y excluyendo los que ya
  tienen el label ai-taken o PR abierta), lo marca con ai-taken y comenta modelo + threadId,
  crea un worktree aislado desde origin/master, implementa el fix, genera evidencia visual
  (PNG o video MP4 con agent-browser y ffmpeg subido a GitHub user-attachments para reproducción
  inline, con fallback a GitHub Gist) y abre una Draft PR con el threadId de T3 Code. Nunca
  activar de forma automática.
---

# Resolución Autónoma de Issues Pendientes

Procedimiento estandarizado para tomar 1 issue abierto del repositorio, resolverlo en un worktree aislado y abrir una Draft PR con evidencia verificable.

## 1. Obtener `threadId` y Verificar Issues Pendientes

1. Llamar a `t3_thread_configure` (sin `threadId`) para obtener tu `threadId` de T3 Code y el modelo activo.
2. Listar los issues abiertos del repositorio usando `list_issues` (`state: "open"`, paginando si hay más páginas).
3. Descartar cualquier issue que:
   - Ya tenga el label `ai-taken`, **o**
   - Ya tenga una PR abierta vinculada o referenciándolo (`pull_request_list` con `state: "open"` si hay dudas).
4. **Si no queda ningún issue pendiente elegible, terminar inmediatamente** sin crear ramas, worktrees, comentarios ni PRs.

## 2. Seleccionar 1 Issue por Prioridad

- Elegir exactamente **1 issue** siguiendo este orden:
  1. Label `Priority` o prefijo `[Alta]` en el título.
  2. Prefijo `[Media]` en el título.
  3. Prefijo `[Baja]` en el título.
  4. Si ninguno tiene prioridad explícita, elegir el más apropiado/accionable.
- Leer el detalle completo con `read_issue` y vincularlo al thread actual con `link_issue`.

## 3. Reclamar el Issue (`ai-taken` + Comentario)

1. Agregar el label `ai-taken` al issue:
   ```bash
   gh issue edit <N> --add-label "ai-taken"
   ```
   - Si `gh` falla por autenticación, ejecutar `gh auth switch` y reintentar; si vuelve a fallar, frenar e informar.
   - Si el label `ai-taken` no existe en el repo, crearlo antes con `gh label create "ai-taken" --description "Issue tomado automáticamente por un agente de IA" --color "6366F1" --force`.
2. Dejar un comentario en el issue con `comment_on_issue` aclarando:
   - Que el issue fue tomado automáticamente por una IA.
   - El modelo en uso (por defecto `Gemini 4 Neon (Medium)`, o el modelo activo reportado por `t3_thread_configure`).
   - El **T3 Code Thread ID** (`<threadId>`).

## 4. Crear Worktree Aislado desde `origin/master`

- Verificar si el thread ya está en un worktree con `t3_worktree_status`.
- Si todavía no está en un worktree para este issue, llamar a `t3_worktree_handoff` como última llamada del turno:
  - `branch`: `fix/issue-<N>-<slug-corto>` (en minúsculas, solo letras, números y guiones).
  - `baseRef`: `origin/master` (o la rama base indicada por la task).
  - `startFromOrigin`: `true`
  - `runSetupScript`: `true`
  - `continuationPrompt`: incluir el número de issue `<N>`, su resumen, el `threadId` y la instrucción de continuar desde el paso 5 de `/Users/bruno/.agents/skills/daily-issue-resolver/SKILL.md`.
- **NUNCA** hacer push a `master` ni a `main`.

## 5. Implementar la Solución y Validar

- Leer y respetar las reglas del repositorio (`AGENTS.md`, `.agents/rules/*`, etc.) antes de editar código.
- Implementar el fix de forma mínima, limpia y enfocada en el issue.
- Ejecutar las validaciones del proyecto (por ejemplo `npm run check`, `npm run lint`, `npm run format:check` y tests relevantes).

## 6. Generar Evidencia y Subirla a GitHub

### Si el cambio es visible en la UI / navegador
1. Usar el servidor local del worktree (revisar `PORT` en `.env`, o levantarlo si no está activo).
2. Usar `agent-browser` para verificar el comportamiento corregido y capturar evidencia:
   - **Screenshot (`.png`)** para correcciones visuales estáticas, o
   - **Video `.mp4` pausado y claro** para flujos interactivos (preferido sobre GIF):
     - Incluir pausas explícitas (`agent-browser wait 700`..`2500`) entre pasos y en el estado clave/error/resultado para que el flujo se entienda con claridad.
     - Codificar con `ffmpeg` a H.264 compatible web (`libx264`, `yuv420p`, `-movflags +faststart`) verificando que pese **menos de 10 MB** (límite de GitHub).
     - Si supera 10 MB, bajar progresivamente la resolución (`720p` → `540p` → `480p` → hasta `360p`) y/o ajustar `-crf` hasta entrar cómodamente debajo de 10 MB:
       ```bash
       ffmpeg -y -i /tmp/evidencia.webm \
         -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow -movflags +faststart \
         /tmp/evidencia.mp4
       # Si supera 10 MB, re-codificar escalando (ej. -vf "scale=-2:480" o hasta -vf "scale=-2:360" con -crf 28)
       ```
   - Cerrar siempre el navegador con `agent-browser close` al terminar.
3. **Subida del video `.mp4` para reproducción inline nativa en GitHub (`user-attachments`)**:
   - Para que GitHub muestre el reproductor `<video>` inline dentro de la PR (en lugar de un link de descarga), subir el `.mp4` usando el navegador integrado de T3 Code (`preview_*` con el perfil `default` del usuario si está logueado en GitHub):
     1. Abrir la PR (una vez creada en el paso 7) con `preview_open` (`profileId: "default"`).
     2. Usar `preview_snapshot` para localizar el `<input type="file">` del editor de la PR o caja de comentario y subir `/tmp/evidencia.mp4` con `preview_act` (`action: "upload"`).
     3. Esperar a que GitHub inyecte la URL `https://github.com/user-attachments/assets/<uuid>` y copiarla en el cuerpo de la PR (en una línea propia para que GitHub la renderice como reproductor nativo).
     4. Cerrar la pestaña abierta con `t3_preview_close`.
   - **Fallback si `preview_*` no está disponible o no hay sesión iniciada en GitHub** (o para screenshots `.png`):
     Subir la evidencia a un **GitHub Gist secreto** vía git (nunca usar paths locales en la PR). Para videos `.mp4` en fallback, generar también una miniatura PNG (`ffmpeg -y -ss 00:00:03 -i /tmp/evidencia.mp4 -frames:v 1 /tmp/poster.png`) y enlazarla al `.mp4`:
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
     - Para MP4 en fallback: `[![Ver video (MP4)](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/poster.png)](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/<archivo>.mp4)`

### Si el cambio es puramente backend / CLI
- Adjuntar en la PR la evidencia clara de los tests / comandos ejecutados (por ejemplo `npm run check`, unit tests o `npm run tinker`).

## 7. Push y Draft PR

1. Commitear los cambios con un mensaje claro y hacer push de la rama:
   ```bash
   git push -u origin <rama>
   ```
2. Crear una PR en modo **Draft** contra `master` usando `pull_request_create` (`draft: true`, `base: "master"`) que incluya:
   - `Closes #<N>`
   - Resumen breve del problema y de la solución.
   - La evidencia visual: URL `https://github.com/user-attachments/assets/...` (si se subió el MP4 vía `preview_*`, actualizando la PR con `pull_request_update` tras subirlo) o imagen/fallback desde `gist.githubusercontent.com` (o evidencia de tests/comandos).
   - El **T3 Code Thread ID**: `<threadId>`.
3. Si algo bloquea la resolución y no es posible completar el fix, dejar un comentario claro en el issue explicando el bloqueo y no tocar `master`.
