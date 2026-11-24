---
name: syloper-deploy
description: Flujo estandarizado de deploy en Syloper (GitHub + ClickUp) usando gh-syloper (brunomollo-syloper) y la API de ClickUp vía 1Password. Usar cuando el usuario pida crear PRs de deploy entre ramas (ej. dev -> release, release -> main), auditar tickets contra un ticket de deploy en ClickUp, hacer ramas de deploy con reverts selectivos y su PR de revert-del-revert, o comentar las PRs en ClickUp.
disable-model-invocation: true
---

# Syloper Deploy

Skill para gestionar deploys de repositorios de Syloper con GitHub (`brunomollo-syloper`) y auditoría contra tickets de deploy en ClickUp.

## Reglas generales

1. **Ramas dinámicas**: Nunca asumir `dev -> release` por defecto; usar siempre las ramas `<head> -> <base>` que indique el usuario.
2. **Links de ClickUp siempre clickeables**: Cada vez que se muestre un ID de ticket de ClickUp en una respuesta, formatearlo como link Markdown:
   `[#<ticket-id>](https://app.clickup.com/t/<ticket-id>)`
3. **ClickUp es SOLO LECTURA por defecto**: Nunca escribir, comentar ni modificar nada en ClickUp salvo que el usuario lo pida explícitamente.
4. **No ensuciar el working tree local**: Si hace falta crear ramas o reverts en un repo local, usar siempre un `git worktree` temporal en `/tmp/...` y eliminarlo al terminar.
5. **Reverts opcionales**: No siempre hace falta crear ramas de revert. Solo ejecutar el flujo de revert si hay inconsistencias y el usuario decide excluir uno o más tickets del deploy.
6. **Auto-merge opcional**: Solo activar auto-merge (`--auto --merge`) si el usuario lo pide.

## Scripts incluidos

Los scripts están en la carpeta `scripts/` de esta skill:

- `scripts/gh.sh` — Encapsula llamadas a GitHub autenticadas como `brunomollo-syloper`:
  - `compare <owner/repo> <base> <head>`: Compara `<base>...<head>`, lista commits no-merge, extrae IDs de ClickUp y detecta cuáles ya existen en `<base>` (hotfixes/PRs paralelas).
  - `create-pr <owner/repo> <base> <head> <title> [body_file]`: Crea la PR.
  - `auto-merge <owner/repo> <pr-number> <on|off>`: Activa o desactiva auto-merge (`merge`).
  - `close-pr <owner/repo> <pr-number> <comment>`: Cierra una PR dejando un comentario.
- `scripts/clickup.sh` — Encapsula llamadas a la API v2 de ClickUp leyendo el token desde 1Password (`op read "op://Private/ClickUp API/token"`):
  - `read-task <ticket-id>`: Lee nombre, estado, descripción en Markdown, tareas vinculadas, subtareas e IDs de ClickUp mencionados.
  - `read-comments <ticket-id>`: Lee los comentarios de un ticket (útil cuando un ticket fue resuelto dentro de otro).
  - `comment <ticket-id> <text>`: Publica un comentario en el ticket (**solo si el usuario lo solicita explícitamente**).

## Flujo de trabajo

### 1. Crear PRs de deploy
Para cada repositorio indicado por el usuario:
1. Ejecutar `scripts/gh.sh compare <owner/repo> <base> <head>` para obtener la lista de commits no-merge y los IDs de tickets.
2. Armar el body de la PR con la lista de commits no-merge en formato `- **<mensaje>**`.
3. Crear la PR con `scripts/gh.sh create-pr <owner/repo> <base> <head> "<título>" [body_file]`.
4. Si el usuario pidió auto-merge, ejecutar `scripts/gh.sh auto-merge <owner/repo> <pr-number> on`.
5. Si el entorno soporta vincular PRs al thread (`link_pull_request` / `link_pull_requests`), vincular cada PR creada.

### 2. Auditoría obligatoria contra el ticket de deploy en ClickUp
Siempre que haya un ticket de deploy en ClickUp (si el usuario no lo pasó todavía, pedirlo o preguntar si quiere auditar contra uno):
1. Leer el ticket con `scripts/clickup.sh read-task <deploy-ticket-id>`.
2. Comparar los IDs de ClickUp listados en el ticket de deploy contra los IDs presentes en los commits de las PRs.
3. **Reportar claramente cualquier inconsistencia** en tres bloques, usando links clickeables `[#<id>](https://app.clickup.com/t/<id>)`:
   - **Coinciden**: En el ticket de deploy y en las PRs.
   - **Faltan en las PRs** (están en el ticket de deploy pero no en las PRs): Si corresponde, revisar `read-comments` y `linked_tasks` por si fue resuelto en otro ticket ya incluido.
   - **Sobran en las PRs** (están en las PRs pero no en el ticket de deploy), separando claramente:
     - **Realmente nuevos (no están en `<base>`)** → **Inconsistencia a revisar**.
     - **Ya presentes en `<base>`** (hotfixes o PRs mergeadas en paralelo).

### 3. Flujo opcional de reverts (solo si el usuario decide excluir tickets)
Cuando el usuario pida excluir uno o más tickets de un repo sin perderlos en `<head>`:
1. Crear un worktree temporal desde `origin/<head>` en una rama `deploy-<base>-<version>`.
2. Hacer `git revert --no-edit <commit>` por cada commit de los tickets a excluir y pushear `deploy-<base>-<version>`.
3. Crear PR de `deploy-<base>-<version>` → `<base>`.
4. Desde `deploy-<base>-<version>`, crear la rama `deploy-<base>-<version>__<head>`, hacer `git revert --no-edit <revert-commit>` por cada revert (para restaurar los cambios en `<head>`), pushear y crear PR contra `<head>`.
   - Si luego se agregan más reverts a `deploy-<base>-<version>`, hacer `git rebase deploy-<base>-<version>` en `deploy-<base>-<version>__<head>`, agregar el nuevo revert-del-revert y pushear con `--force-with-lease`.
5. Eliminar el worktree temporal.
6. Si existía una PR previa `<head> -> <base>` reemplazada por esta, avisar al usuario (y cerrarla solo si lo confirma).

### 4. Comentario en ClickUp (solo si el usuario lo pide)
Si el usuario solicita dejar las PRs comentadas en el ticket de deploy, usar `scripts/clickup.sh comment <deploy-ticket-id> "<texto>"` respetando el formato pedido, por ejemplo:

```text
Pull Request para desplegar a release
main: <PR_BACK_RELEASE>
front: <PR_FRONT_RELEASE>

rama de reverts para no pasar todos los cambios:
back: <PR_BACK_DEV>
```
