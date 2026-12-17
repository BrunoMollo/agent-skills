---
name: commit
description: Usar siempre al momento de hacer un git commit. Define el formato de mensaje enfocado en resultados y la metadata del agente (committer y trailers de sesión/thread por harness).
---

# Convención de Commits

## 1. Mensaje del commit

- Debe ser **corto** e indicar **qué logra / el resultado**, no una descripción mecánica de qué cambia en el código.
- Ejemplo: `fix(web): new threads no longer spike CPU`
- Si hay una PR asociada, incluir el link en la descripción del commit como `PR: <link>`.

## 2. Metadata del agente

- Setear al agente como **committer** indicando el modelo y su nivel de razonamiento:
  - `GIT_COMMITTER_NAME="<Modelo> (<nivel de razonamiento>)"`
  - `GIT_COMMITTER_EMAIL="agent@t3code.local"`
- Agregar al final del mensaje de commit los trailers correspondientes al harness en el que estés corriendo (solo los que tengan valor definido):
  - **T3 Code** (`$T3CODE_THREAD_ID`): `T3-Thread: <threadId>`
  - **Claude Code** (`$CLAUDE_CODE_SESSION_ID`): `Claude-Session: <sessionId>`
  - **Antigravity** (`$ANTIGRAVITY_CONVERSATION_ID`): `Antigravity-Conversation: <conversationId>`
  - **Codex** (`$CODEX_THREAD_ID`, o `$CODEX_SESSION_ID` como fallback): `Codex-Thread: <threadId>`
  - **Cursor** (`$CURSOR_AGENT_CHAT_ID`): `Cursor-Chat: <chatId>`

## Ejemplo completo

```bash
GIT_COMMITTER_NAME="<Modelo> (<nivel de razonamiento>)" \
GIT_COMMITTER_EMAIL="agent@t3code.local" \
git commit -m "fix(web): new threads no longer spike CPU

PR: <link>
T3-Thread: <threadId>
Antigravity-Conversation: <conversationId>"
```
