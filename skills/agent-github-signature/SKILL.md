---
name: agent-github-signature
description: >-
  Usar siempre al publicar un comentario, review, issue o pull request en GitHub.
  Define el formato estándar de firma al pie con el modelo en uso y el thread de T3 Code.
---

# Firma de agente en GitHub

Al publicar cualquier **pull request**, **review**, **comentario en PR** o **comentario/issue en GitHub**, agregar al final del cuerpo la firma estándar.

## Cómo obtener los datos

1. Para obtener el `threadId` de T3 Code, leer directamente la variable de entorno `$T3CODE_THREAD_ID` (ej. `echo "$T3CODE_THREAD_ID"`). **No correr `env | grep -i t3`**, ya que imprime todo el `PATH` y desperdicia tokens.
2. Si además necesitás consultar el modelo activo (o `$T3CODE_THREAD_ID` no está definida) y `t3_thread_configure` está disponible, llamarla sin `threadId`.
3. Usar el **nombre legible del modelo** (por ejemplo, `Gemini 4 Neon (Medium)`).

## Formato

Agregar al final del texto, alineado a la derecha:

```markdown
---
<p align="right"><sub><code><threadId></code><br>🤖 <Nombre legible del modelo></sub></p>
```

Si no estás corriendo dentro de T3 Code (no hay `threadId`), omitir el segmento del thread:

```markdown
---
<p align="right"><sub>🤖 <Nombre legible del modelo></sub></p>
```
