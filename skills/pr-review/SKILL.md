---
name: pr-review
description: >-
  Revisa una pull request con tres subagentes en paralelo para seguridad, reutilización de código
  existente y bugs o casos borde, y publica comentarios en línea en la pull request. Usar cuando
  el usuario pida revisar una pull request o hacer code review.
---

# Revisión de pull requests

Revisa una pull request con tres subagentes en paralelo y deja comentarios en línea sobre los hallazgos reales para que el autor los resuelva.

## Entrada

Toma la pull request indicada por el usuario como enlace o número. Si el usuario no indica una, usa la pull request de la rama actual. Si no existe, pide el dato antes de empezar.

## Preparación

1. Lee los metadatos, el diff y los comentarios previos de la pull request con `pull_request_read`. Si esa herramienta no está disponible, usa `gh pr view` y `gh pr diff`.
2. Registra los hallazgos ya comentados o resueltos para no repetirlos.
3. Verifica si el usuario autenticado es el autor de la pull request, ya que GitHub impide enviar `request-changes` sobre una pull request propia.

## Subagentes en paralelo

Lanza tres subagentes de solo lectura en paralelo. Entrega a cada uno el diff, la lista de archivos modificados y el acceso al repositorio.

- Seguridad. Revisa inyecciones, validación de entradas, autenticación, autorización, exposición de secretos o datos sensibles, permisos y dependencias inseguras.
- Reutilización. Busca en el repositorio componentes, hooks, utilidades o patrones existentes que resuelvan lo mismo que el código nuevo y propone reutilizarlos en lugar de duplicar lógica.
- Bugs y casos borde. Revisa errores de lógica, valores nulos o vacíos, condiciones de carrera, manejo de errores, regresiones y casos límite.

Cada subagente devuelve solo hallazgos verificados con el archivo, la línea exacta en el diff, el problema y una acción concreta para resolverlo. Si no encuentra problemas reales, devuelve una lista vacía.

## Consolidación y comentarios

1. Combina las respuestas de los tres subagentes y descarta duplicados, falsos positivos y puntos ya comentados en la pull request.
2. Verifica en el código real que cada componente o utilidad sugerida para reutilizar exista y sirva para ese caso.
3. Publica una única revisión con comentarios en línea sobre las líneas del diff usando `pull_request_review`, o `gh api` si la herramienta no está disponible.
4. Cada comentario en línea incluye el eje, el problema concreto y la solución propuesta.
5. Usa esta plantilla para el cuerpo resumen de la revisión (`body`), marcando cada eje con `✅` si no hubo hallazgos o `⚠️` si los hubo, y agrega al pie la firma definida en la skill `agent-github-signature`:

```markdown
## Code Quality Review

- ⚠️ **Seguridad:** <resumen breve de hallazgos>
- ✅ **Reutilización:** Sin problemas detectados.
- ✅ **Bugs y casos borde:** Sin problemas detectados.

<!-- Firma según la skill agent-github-signature -->
```

6. Usa el veredicto `request-changes` si hay problemas de seguridad, bugs reales o duplicación importante y el usuario no es el autor. Usa `comment` si son observaciones menores o si la pull request es propia.
7. Si no hay hallazgos válidos, informa al usuario y no apruebes sin confirmación.
8. Si alguno de los comentarios deja preguntas abiertas o puntos ambiguos que requieran respuesta o decisión humana, agrega el label `needs-human-input` a la pull request:
   ```bash
   gh pr edit <PR> --add-label "needs-human-input"
   ```
   Si el label no existe en el repositorio, créalo antes con:
   ```bash
   gh label create "needs-human-input" --description "PR con preguntas o puntos ambiguos esperando respuesta o decisión humana" --color "F59E0B" --force
   ```
   Si `gh` falla por autenticación, ejecuta `gh auth switch` y reintenta.

## Reglas

- No modifiques archivos ni hagas push.
- No reportes estilo, formato ni detalles que cubra un linter.
- No apruebes ni mergees la pull request sin confirmación explícita del usuario.
