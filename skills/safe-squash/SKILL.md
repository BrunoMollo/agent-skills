---
name: safe-squash
description: Reorganiza y hace squash de los commits de una rama en commits atómicos, creando primero una rama backup y verificando que el diff final contra la rama base sea idéntico antes de pushear. Usar siempre que el usuario pida hacer un squash, limpiar historial o reordenar commits de una PR.
---

# Safe Squash de Rama

Reescribe el historial de la rama actual en commits limpios y atómicos sin alterar el diff final de la PR.

## Reglas

- **Nunca** hacer push a `main` o `master`.
- Crear siempre una rama backup antes de reescribir historial.
- Cada commit resultante debe ser atómico, compilar y tener sus tests juntos (por ejemplo, schema + `.spec.ts`).
- Usar siempre `git push --force-with-lease`, nunca `--force`.
- Seguir la skill `commit` del repositorio si existe.

## Pasos

### 1. Inspeccionar la rama contra el merge-base

```bash
BASE=$(git merge-base origin/master HEAD)
git log --oneline "$BASE..HEAD"
git diff --stat "$BASE..HEAD"
```

Verificar que la rama actual no sea `main` ni `master` y que el working tree esté limpio (`git status`).

### 2. Crear una rama backup

```bash
CURRENT_BRANCH=$(git branch --show-current)
BACKUP_BRANCH="backup/${CURRENT_BRANCH}-$(date +%Y%m%d-%H%M%S)"
git branch "$BACKUP_BRANCH"
```

### 3. Planificar los commits atómicos

Agrupar los archivos modificados en commits lógicos y atómicos (código + tests correspondientes juntos). Si hay dudas sobre la agrupación, confirmar el plan antes de reescribir.

### 4. Resetear al merge-base y crear los commits atómicos

```bash
git reset --soft "$BASE"
git reset HEAD
```

Luego, para cada grupo lógico:

```bash
git add <archivos-del-grupo>
git commit -m "<mensaje siguiendo la skill commit>"
```

### 5. Verificar que el diff final sea idéntico al backup

```bash
git diff "$BACKUP_BRANCH" HEAD
```

El output **debe estar vacío**. Si hay alguna diferencia, revisarla y corregirla antes de continuar.

### 6. Pushear con `--force-with-lease` y limpiar el backup

```bash
git push --force-with-lease origin "$CURRENT_BRANCH"
git branch -D "$BACKUP_BRANCH"
```
