---
name: siempre-que-el-usuario-te-pida-agregar-o-modificar-una-skill
description: >-
  Usar siempre que el usuario pida agregar, modificar o eliminar una skill en ~/.agents/skills.
  Asegura que tras cualquier cambio en las skills se corra el script ./stow.sh (cuando se agrega
  o borra una skill) y se haga commit y push en el repositorio ~/.agents.
---

# Gestión de Skills (`~/.agents`)

Siempre que el usuario pida **agregar, modificar o eliminar** una skill en `/Users/bruno/.agents/skills`, seguir obligatoriamente estos pasos al finalizar los cambios:

## 1. Actualizar symlinks con Stow
Si se **agregó** o se **eliminó** una skill (o si hace falta refrescar los symlinks), ejecutar desde `/Users/bruno/.agents`:

```bash
bash ./stow.sh
```

## 2. Commit y Push
Siempre que se **agregue, modifique o elimine** una skill, hacer commit y push de los cambios en `/Users/bruno/.agents`:

```bash
cd /Users/bruno/.agents
git add -A
git commit -m "<mensaje descriptivo del cambio>"
git push
```
