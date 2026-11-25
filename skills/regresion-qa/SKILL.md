---
name: regresion-qa
disable-model-invocation: true
description: >-
  SOLO usar cuando el usuario invoque o pida explícitamente esta skill. Ejecuta QA exploratorio
  o de regresión con agent-browser sobre main o una URL dada, genera evidencia visual en GitHub,
  evita duplicados y crea issues estandarizados con gh CLI. Nunca activar de forma automática.
---

# Regresión QA (`main` / URL dada)

Procedimiento para detectar bugs en entornos ya integrados (`main`, staging o una URL indicada por el usuario) y reportarlos como **GitHub Issues** sin duplicados.

> **Obligatorio:** Antes de comenzar, leer [qa-browser-guide.md](/Users/bruno/.agents/shared/qa-browser-guide.md) y seguir todas sus reglas de herramientas, exploración con `agent-browser`, evidencia visual y estructura de bugs.

## 1. Pre-checks y Deduplicación

1. Confirmar la `<URL>` (y credenciales, si aplica) y la sección a testear indicadas por el usuario. Si falta la URL, pedirla antes de empezar.
2. Ejecutar los pre-checks de [qa-browser-guide.md](/Users/bruno/.agents/shared/qa-browser-guide.md).
3. **Revisar issues existentes antes de crear cualquier issue**:
   ```bash
   gh issue list --state all --limit 100
   gh issue list --state open --search "<sección o palabra clave>"
   ```
   - Si el bug ya tiene un issue abierto equivalente, **no crear uno nuevo**. Informar al usuario que ya existe (con su `#número`).
4. Revisar `gh label list` para usar solo labels existentes (`bug`, `Priority`, etc.).

## 2. Exploración y Evidencia

- Seguir las secciones **2 (Exploración)** y **3 (Evidencia Visual)** de [qa-browser-guide.md](/Users/bruno/.agents/shared/qa-browser-guide.md).

## 3. Reporte como GitHub Issue (`gh issue create`)

- **Título:** `[Alta|Media|Baja] <Módulo>: <resumen claro del bug>`
- **Labels:** `bug` (y `Priority` para `[Alta]` si existe en el repo).
- **Body:** usar exactamente la plantilla de [qa-browser-guide.md](/Users/bruno/.agents/shared/qa-browser-guide.md) con `--body-file - <<'EOF'`, agregando al pie la firma definida en la skill `agent-github-signature`.
- **Vincular cada issue creado** al thread actual con `link_issue` (si está disponible).

## 4. Validación Final

- Confirmar que ningún issue duplica uno ya existente.
- Validar las URLs de evidencia (`HTTP/2 200`) y hacer spot-check con `gh issue view <num> --json body --jq '.body'`.
