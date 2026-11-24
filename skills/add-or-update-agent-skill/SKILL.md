---
name: add-or-update-agent-skill
description: >-
  Usar siempre que el usuario pida agregar, modificar o eliminar una skill en ~/.agents/skills.
  Asegura que tras cualquier cambio en las skills se ejecute ./stow.sh (cuando se agrega o
  borra una skill), commit y push en el repositorio ~/.agents en un solo comando con &&.
---

# Add or Update Agent Skill

Siempre que el usuario pida **agregar, modificar o eliminar** una skill en `/Users/bruno/.agents/skills`, ejecutar al finalizar los cambios en **un solo comando con `&&`**:

- Si se **agregó o eliminó** una skill (incluir `bash ./stow.sh`):
```bash
cd /Users/bruno/.agents && bash ./stow.sh && git add -A && git commit -m "<mensaje descriptivo del cambio>" && git push
```

- Si solo se **modificó** una skill existente:
```bash
cd /Users/bruno/.agents && git add -A && git commit -m "<mensaje descriptivo del cambio>" && git push
```
