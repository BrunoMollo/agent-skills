---
name: commit
description: Usar siempre al momento de hacer un git commit. Define el formato de mensaje enfocado en resultados y la metadata del agente (committer y trailers T3-Thread y Claude-Session).
---

# Convención de Commits

## 1. Mensaje del commit

- Debe ser **corto** e indicar **qué logra / el resultado**, no una descripción mecánica de qué cambia en el código.
- Ejemplo: `fix(web): new threads no longer spike CPU`

## 2. Metadata del agente

- Setear al agente como **committer** indicando el modelo y su nivel de razonamiento:
  - `GIT_COMMITTER_NAME="<Modelo> (<nivel de razonamiento>)"`
  - `GIT_COMMITTER_EMAIL="agent@t3code.local"`
- Si estás corriendo dentro de T3 Code, agregar al final del mensaje de commit el trailer:
  - `T3-Thread: <threadId>`
- Si estás corriendo en Claude Code, agregar también el trailer con el valor de `$CLAUDE_CODE_SESSION_ID`:
  - `Claude-Session: <sessionId>`

## Ejemplo completo

```bash
GIT_COMMITTER_NAME="<Modelo> (<nivel de razonamiento>)" \
GIT_COMMITTER_EMAIL="agent@t3code.local" \
git commit -m "fix(web): new threads no longer spike CPU

T3-Thread: <threadId>
Claude-Session: <sessionId>"
```
