---
name: status
description: Usar cuando el usuario dice "status" o pregunta por el status/estado del thread (ej. "¿cuál es el status?", "¿en qué quedó esto?", "status del thread"). Pone al usuario al día sobre un thread viejo con mínima carga cognitiva, o lo cierra si el trabajo ya no hace falta.
---

# Status

Basada en [`catch-up` de t3dotgg/tstack](https://github.com/t3dotgg/tstack/blob/main/skills/catch-up/SKILL.md).

Devolver al usuario al flujo de un thread viejo con mínima carga cognitiva, o
limpiarlo si el trabajo ya no es necesario.

Un pedido de "status" autoriza a cerrar las PRs/issues propias de este thread,
publicar el comentario de handoff al compañero, hacer rebase con
`--force-with-lease`, limpiar recursos iniciados por la tarea y hacer settle en
el caso Drop. Nunca mergear ni cerrar la PR de un compañero. Usar
`agent-github-signature` para todo comentario en GitHub.

## 1. Verificar si el trabajo sigue haciendo falta

Hacer fetch del último `origin` y verificar contra GitHub en vivo y la rama
default actual:

- ¿Nuestra PR ya fue mergeada o cerrada?
- ¿El problema sigue existiendo en la rama default (no fue arreglado, removido
  u obsoletado por una arquitectura más nueva)?
- ¿Un compañero del equipo ya está más avanzado (fix mergeado o PR abierta más
  avanzada)?
- ¿Sigue siendo lo suficientemente significativo para merecer la atención del
  usuario?

Elegir **DROP** solo cuando la evidencia es clara. Elegir **CONTINUE** cuando el
trabajo sigue haciendo falta o cuando descartarlo es una decisión dudosa.

## 2A. DROP — cerrar, notificar, limpiar, settle

1. **Cerrar:** Cerrar las PR(s) abiertas de este thread y los issues obsoletos
   que abrimos, con un motivo de una línea. Si se cierra a favor de una PR
   *abierta* de un compañero, dejar abierto el issue compartido del bug/feature
   para que su PR lo cierre.
2. **Notificar:** Si se cerró a favor de una PR abierta de un compañero,
   comentar en su PR diciendo que la nuestra (con link) se cerró a favor de la
   suya y pidiéndole que avise directamente al usuario si la suya no se va a
   mergear.
3. **Limpiar:** Detener procesos y recursos iniciados por la tarea (dev
   servers, watchers, túneles, procesos de preview, bases/ramas temporales)
   estrictamente por handle registrado (task ID, PID tras verificar su línea de
   comando, nombre de DB/rama) — nunca por puerto, nombre de proceso o patrón.
   Dejar intactos los datos compartidos, los ítems sin handle y los archivos
   sucios del worktree que pertenecen al usuario, y anotarlos. En T3 Code,
   llamar `unwatch_pull_request` si se está observando la PR.
4. **Settle:** Si cada cierre y comentario salió bien, llamar
   `t3_thread_organize` con `settle` como última tool call cuando se está en T3
   Code, y luego publicar un recibo breve. Ante cualquier falla, reportar el
   bloqueo y dejar el thread sin settle.

## 2B. CONTINUE — modernizar y ELI5

1. **Modernizar:**
   - Revisar los cambios de la rama base desde la divergencia en busca de
     conflictos conceptuales (APIs cambiadas, invariantes, paths borrados o
     movidos) — un rebase limpio no prueba que la implementación siga
     encajando.
   - Si el objetivo sigue vigente pero la implementación ya no encaja, frenar
     antes de pushear y anotar en el ELI5 la reescritura creíble más chica.
   - Si no, hacer rebase sobre la base recién fetcheada (usar un worktree
     descartable si el activo tiene ediciones sin commitear del usuario),
     verificar la intención con `git range-diff`, correr checks focalizados del
     área tocada y pushear con `--force-with-lease` contra el SHA del head
     previo al rebase.
   - Si todavía no hay PR, hacer rebase de una rama local limpia sobre la
     última base y dejar intactas las ediciones sucias.
2. **ELI5:** Dejar el thread sin settle y resumir en lenguaje simple para que el
   usuario lo pueda escanear en 15 segundos (sin logs de commits ni relato del
   diff):
   - **Qué es:** una oración sobre el problema y por qué sigue importando.
   - **En qué está:** link de PR/issue, qué está construido, estado del
     rebase/rework y estado en vivo de CI/review.
   - **Qué falta:** 1–3 bullets con bloqueos reales o trabajo pendiente.
   - **Próximo paso:** una acción concreta o una única decisión, con la
     recomendación primero.
