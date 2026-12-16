---
name: pr-testing-qa
disable-model-invocation: true
description: >-
  SOLO usar cuando el usuario invoque o pida explícitamente esta skill. Ejecuta QA funcional y
  visual con agent-browser sobre una rama con una PR en desarrollo (todavía no mergeada), genera
  evidencia visual y reporta los hallazgos directo en la PR en GitHub (review con request-changes
  o comentario con checklist) sin ensuciar el backlog de issues. Nunca activar de forma automática.
---

# PR Testing QA (Rama con PR en desarrollo)

Procedimiento para testear cambios de una **Pull Request abierta** y dejar los hallazgos documentados directamente en la PR en GitHub.

> **Obligatorio:** Antes de comenzar, leer [qa-browser-guide.md](/Users/bruno/.agents/shared/qa-browser-guide.md) y seguir todas sus reglas de herramientas, exploración con `agent-browser`, evidencia visual y estructura de bugs.

## 1. Pre-checks y Contexto de la PR

1. Confirmar la PR (número, URL o rama actual) y la `<URL>` donde corre esa rama (preview deploy o servidor local). Si falta la URL, pedirla antes de empezar.
2. Ejecutar los pre-checks de [qa-browser-guide.md](/Users/bruno/.agents/shared/qa-browser-guide.md).
3. Inspeccionar la PR y sus comentarios previos para entender el alcance y **no repetir hallazgos ya reportados**:
   ```bash
   gh pr view <PR> --json number,title,author,headRefName,headRefOid,baseRefName,url,files
   gh pr view <PR> --comments
   ```
4. Verificar si el usuario autenticado en `gh` es el autor de la PR (GitHub no permite `--request-changes` ni `--approve` sobre tu propia PR):
   ```bash
   GH_USER=$(gh api user --jq '.login')
   ```

## 2. Exploración y Evidencia

- Enfocar la exploración en la funcionalidad introducida/modificada por la PR y sus flujos adyacentes.
- Seguir las secciones **2 (Exploración)** y **3 (Evidencia Visual)** de [qa-browser-guide.md](/Users/bruno/.agents/shared/qa-browser-guide.md).
- Para videos `.mp4` inline en `user-attachments`, subirlos desde el editor de comentarios de la PR (o usar el fallback de Gist).

## 3. Revisión de cobertura de casos de prueba (subagente hijo)

Antes de publicar el informe en la PR:

1. Lanzar un subagente hijo (solo lectura, sin editar código ni publicar en GitHub) pasándole:
   - El alcance de la PR (título, descripción y archivos modificados).
   - La lista completa de casos de prueba ejecutados en el paso 2 y sus resultados.
2. El subagente hijo debe evaluar esa lista y responder si falta algún caso de prueba relevante dentro del alcance (por ejemplo edge cases, estados vacíos o de error, validaciones, permisos o flujos adyacentes), o confirmar que la cobertura es suficiente.
3. Si el subagente hijo indica casos faltantes, el agente padre debe ejecutar esos casos extra en el navegador, capturar la evidencia visual de cualquier bug nuevo encontrado e incorporarlos antes de pasar al paso 4.

## 4. Reporte en la PR en GitHub

Agrupar todos los hallazgos de la corrida en un **único review o comentario** sobre la PR, indicando siempre el commit testeado (`headRefOid` corto) y la `<URL>`.

### Reglas según resultado y autoría

1. **Se encontraron bugs introducidos por la PR**:
   - **Si `GH_USER != author`**:
     - Con al menos un bug `[Alta]` o `[Media]` → `gh pr review <PR> --request-changes --body-file - <<'EOF'`
     - Solo bugs `[Baja]` o detalles menores → `gh pr review <PR> --comment --body-file - <<'EOF'`
   - **Si `GH_USER == author`** (PR propia):
     - Usar `gh pr comment <PR> --body-file - <<'EOF'` con checklist de tareas (`- [ ] [Prioridad] <Módulo>: <resumen>`) al inicio para que GitHub muestre el contador de pendientes antes del merge.
2. **No se encontraron bugs (QA aprobado)**:
   - Si `GH_USER != author`: `gh pr review <PR> --approve --body-file - <<'EOF'` (o `--comment` si el usuario prefiere no aprobar automáticamente).
   - Si `GH_USER == author`: `gh pr comment <PR> --body-file - <<'EOF'` indicando QA OK sobre el commit `<sha>` y la `<URL>`.
3. **Bugs preexistentes (fuera del scope de la PR, ya presentes en `main`)**:
   - **No bloquear la PR** por bugs que no introdujo. Mencionarlo brevemente en una sección `### Notas fuera de scope` o reportarlo aparte como issue con la skill `regresion-qa`.
4. **Preguntas abiertas o puntos ambiguos para decisión humana**:
   - Si el reporte deja preguntas o comportamientos ambiguos que requieran respuesta o decisión humana, agregar el label `needs-human-input` a la PR:
     ```bash
     gh pr edit <PR> --add-label "needs-human-input"
     ```
     Si el label no existe en el repositorio, crearlo antes con:
     ```bash
     gh label create "needs-human-input" --description "PR con preguntas o puntos ambiguos esperando respuesta o decisión humana" --color "F59E0B" --force
     ```
     Si `gh` falla por autenticación, ejecutar `gh auth switch` y reintentar.

### Plantilla de Review / Comentario en la PR

```markdown
## QA Review — `<sha_corto>`

- **URL testeada:** `<URL>`
- **Resultado:** `Cambios requeridos` | `Observaciones menores` | `Aprobado`

### Resumen de hallazgos
- [ ] [Alta] <Módulo>: <resumen claro del bug>
- [ ] [Media] <Módulo>: <resumen claro del bug>

---

## [Alta] <Módulo>: <resumen claro del bug>
<!-- Repetir la plantilla de bug de qa-browser-guide.md (Ruta afectada, Problema para el usuario, Descripción del problema, Comandos para reproducir, Evidencia) -->

<!-- Firma según la skill agent-github-signature -->
```

## 5. Validación Final

- Validar que todas las URLs de evidencia devuelvan `HTTP/2 200`.
- Hacer spot-check del review/comentario publicado con `gh pr view <PR> --comments` para confirmar que el Markdown y la evidencia quedaron limpios.
