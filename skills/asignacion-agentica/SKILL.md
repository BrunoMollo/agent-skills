---
name: asignacion-agentica
description: >-
  Selecciona y reclama 1 issue abierto pendiente del repositorio (excluyendo los que ya tienen el
  label ai-taken, experimentation needed o una PR abierta), priorizando por Priority / [Alta] >
  [Media] > [Baja] > más accionable, lo vincula al thread actual, le agrega el label ai-taken y
  comenta la asignación con la firma de agent-github-signature.
---

# Asignación agéntica de issues

Procedimiento para encontrar, priorizar y reclamar 1 issue pendiente del repositorio antes de comenzar su resolución.

## 1. Obtener threadId y verificar issues pendientes

1. Llamar a `t3_thread_configure` sin `threadId` para obtener tu `threadId` de T3 Code y el modelo activo.
2. Listar los issues abiertos del repositorio usando `list_issues` con `state: "open"`, paginando si hay más páginas.
3. Descartar cualquier issue que ya tenga el label `ai-taken`, el label `experimentation needed` o una PR abierta vinculada o referenciándolo. Usar `pull_request_list` con `state: "open"` si hay dudas.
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
