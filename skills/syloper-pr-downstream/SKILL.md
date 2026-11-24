---
name: syloper-pr-downstream
description: "Downstream de una pull request a ramas bajas. Cherry-pick de sus commits sobre cada rama destino, rama con sufijo __destino, y una pull request por destino. Usar cuando pidan bajar cambios, bajar una PR, downstream a dev o release, o cherry-pick a entornos bajos."
---

# Bajar una pull request

El usuario pasa una pull request y una o más ramas destino. Abrí una pull request nueva por cada rama destino. Cada una lleva solo los commits de la pull request de origen, aplicados sobre esa rama.

## Entrada

Pedí la pull request de origen y las ramas destino si falta alguna. La pull request puede ser un enlace o un número más el repositorio. No asumas `dev` ni `release`.

## Reglas

- No mergees ninguna pull request.
- No modifiques la pull request de origen ni su rama.
- No uses el working tree del repo. Creá un worktree en `/tmp` y borralo al terminar.
- El nombre de la rama nueva es el nombre de la rama head, más `__`, más el nombre de la rama destino. Head `feat/login` y destino `release` dan `feat/login__release`.
- Si esa rama ya existe en origin, o ya hay una pull request abierta de esa rama hacia el destino, no la pises. Reportala y seguí con el siguiente destino.
- Si un cherry-pick conflictúa, abortá ese cherry-pick, borrá el worktree y paré ese destino. No resuelvas el conflicto. Reportá el hash y los archivos. Seguí con el siguiente destino.
- Si un commit ya está en la rama destino, saltealo y decilo. Si no queda ningún commit, no abras pull request.

## Pasos por rama destino

1. Leé la pull request con `gh pr view`. Anotá el repositorio, la rama head, el título y el hash de cada commit, del más viejo al más nuevo. Descartá commits de merge.
2. Hacé `git fetch origin <destino>`.
3. Creá un worktree en `/tmp` desde `origin/<destino>` con la rama `<head>__<destino>`.
4. Hacé cherry-pick de esos hashes, en ese orden.
5. Pusheá la rama con `-u`.
6. Abrí la pull request con base `<destino>` y head `<head>__<destino>`. Usá el título de la pull request de origen. En el cuerpo, el enlace de la pull request de origen y la lista de hashes.
7. Borrá el worktree.
8. Si la sesión puede vincular pull requests al thread, vinculá cada una creada.

## Salida

La respuesta final es solo este bloque. No nombres la rama head, los hashes ni el worktree. El título va en negrita. Cada renglón siguiente va en negrita y en su propia línea: primero la rama base de la pull request de origen, después cada destino, en el orden pedido.

**Pull requests**

**<base>:** <enlace de la pull request de origen>
**<destino>:** <enlace de la pull request creada>

Si un destino no tiene pull request, ese renglón lleva el motivo en lugar del enlace.
