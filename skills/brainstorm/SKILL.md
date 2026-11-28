---
name: brainstorm
description: >-
  Sesión de brainstorming técnico/UX a partir de un issue de GitHub. Prototipa múltiples
  alternativas en ramas locales descartables, muestra links en localhost y capturas con
  agent-browser, itera con el usuario y documenta la decisión final en el issue.
---

# Brainstorm

## Entrada

- Issue de GitHub (URL, número o clave).
- Verificar que tenga el label `experimentation needed`; si no lo tiene, agregarlo.

## Flujo de trabajo

1. **Leer el issue** y entender el problema y contexto.
2. **Proponer múltiples ideas** distintas para resolverlo.
3. **Prototipar en local**: implementar cada idea en su propia rama local (o worktree) con código descartable, pensado solo para probar en local (sin pushear ni abrir PRs).
4. **Presentar en el chat**:
   - Links a `localhost` para ver cada alternativa funcionando.
   - Capturas de pantalla tomadas con `agent-browser` que muestren la idea principal de cada propuesta.
5. **Iterar**: aplicar modificaciones o nuevas variantes según el feedback del usuario hasta converger en una solución.

## Cierre en el issue

Cuando el usuario confirme la decisión final:

1. **Publicar un comentario en el issue** (con la firma de `agent-github-signature`) que contenga:
   - **Ideas propuestas**: lista con ítems cortos de un solo renglón.
   - **Justificación**: un párrafo explicando por qué se eligió la opción ganadora.
   - **Solución elegida**: descripción más elaborada del enfoque final. Se puede adjuntar una de las capturas indicando debajo:
     `<sub>Referencia visual de prototipo descartable.</sub>`
2. **Quitar el label** `experimentation needed` del issue.
