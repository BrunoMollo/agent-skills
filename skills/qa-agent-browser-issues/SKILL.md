---
name: qa-agent-browser-issues
disable-model-invocation: true
description: >-
  SOLO usar cuando el usuario invoque o pida explícitamente esta skill. Ejecuta QA exploratorio
  con agent-browser sobre la URL y sección que indique el usuario, genera evidencia visual
  (GIFs grabados y PNGs anotados con ffmpeg drawbox) subida a GitHub Gist, evita duplicados
  y crea issues estandarizados en GitHub con gh CLI. Nunca activar de forma automática.
---

# QA con `agent-browser` y Reporte de Issues en GitHub

Procedimiento estandarizado para detectar bugs en la UI, producir evidencia visual alojada en GitHub y reportar issues sin duplicados.

## 1. Pre-checks y Deduplicación (Obligatorio)

1. Confirmar la `<URL>` (y credenciales, si aplica) indicadas por el usuario. Si falta la URL, pedirla antes de empezar.
2. Verificar herramientas y conectividad:
   ```bash
   which agent-browser ffmpeg gh
   gh auth status
   curl -sI "<URL>" | head -n 5
   ```
   - Si `gh` falla por autenticación, ejecutar `gh auth switch`; si vuelve a fallar, frenar e informar al usuario.
3. **Revisar issues existentes antes de crear cualquier issue** (evitar duplicados):
   ```bash
   gh issue list --state all --limit 100
   gh issue list --state open --search "<sección o palabra clave>"
   ```
   - Si el bug ya tiene un issue abierto equivalente, **no crear uno nuevo**. Informar al usuario que ya existe (con su `#número`).
   - Revisar `gh label list` para usar solo labels existentes (`bug`, `Priority`, etc.).
4. Obtener el `threadId` actual de T3 Code (si `t3_thread_configure` está disponible, llamarla sin `threadId`) para incluirlo en el pie del issue.

## 2. Exploración de UI con `agent-browser`

- Abrir `<URL>` con `agent-browser` (iniciar sesión si el usuario pasó credenciales).
- Explorar la sección indicada por el usuario buscando cualquier tipo de bugs (funcionales, de flujo, de interfaz, responsive, consola con `agent-browser errors`, etc.).
- Cerrar siempre el navegador con `agent-browser close` al terminar.

## 3. Evidencia Visual Alojada en GitHub (Nunca paths locales)

Elegir formato según el tipo de bug:

### A. Bugs interactivos -> Video con `agent-browser record` + GIF con `ffmpeg`
```bash
agent-browser record start /tmp/bug.mp4 --cursor --fps 12
# ... pasos de reproducción ...
agent-browser record stop

ffmpeg -y -i /tmp/bug.mp4 \
  -vf "fps=10,scale=900:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=128[p];[s1][p]paletteuse=dither=bayer" \
  -loop 0 /tmp/bug.gif -loglevel error
```

### B. Bugs estáticos / visuales -> PNG anotado con `ffmpeg drawbox`
```bash
ffmpeg -y -i input.png \
  -vf "drawbox=x=<X>:y=<Y>:w=<W>:h=<H>:color=red@0.95:t=4" \
  output-annotated.png -loglevel error
```
- Convención de colores: **rojo** para el defecto principal, **naranja** para defectos secundarios o zonas vacías, **verde** para el contexto/selección que dispara el bug.
- **Inspeccionar visualmente** el PNG anotado antes de subirlo para confirmar alineación exacta.

### C. Subida a GitHub Gist (secreto) y verificación
No commitear capturas en el repositorio del proyecto. Subir todos los PNG/GIF a un GitHub Gist secreto del usuario:
```bash
GIST_URL=$(printf "QA assets\n" | gh gist create -f README.md -d "QA screenshots/GIFs" -)
GIST_ID=$(basename "$GIST_URL")
TOKEN=$(gh auth token)
git clone "https://x-access-token:${TOKEN}@gist.github.com/${GIST_ID}.git" /tmp/qa-gist
cp <archivos>.png <archivos>.gif /tmp/qa-gist/
(cd /tmp/qa-gist && git add . && git commit -m "Add QA media" && git push)
rm -rf /tmp/qa-gist

# Obtener raw_url exacto y verificar HTTP 200
RAW_URL=$(gh api "gists/${GIST_ID}" --jq '.files["<archivo>"].raw_url')
curl -sI "$RAW_URL" | grep -iE "^http|^content-type"
```

## 4. Formato de Issues en GitHub (`gh issue create`)

Reglas estrictas:
- **Prioridad SOLO en el título**, nunca como sección en el body:
  `[Alta|Media|Baja] <Módulo>: <resumen claro del bug>`
- **Labels**: `bug` (y `Priority` para `[Alta]` si existe en el repo).
- **Usar siempre `--body-file - <<'EOF'`** (heredoc con comillas simples) para evitar expansión de backticks en shell.
- **Vincular cada issue creado** al thread actual con `link_issue` (si está disponible).

### Plantilla de body

```markdown
### Ruta afectada
- `/ruta/donde/ocurre`

### Problema para el usuario
- Explicación en lenguaje claro del dolor o fricción real que sufre el usuario al operar la pantalla (sin jerga técnica ni nombres internos de variables).

### Descripción del problema
Detalle técnico conciso, causa raíz (si se identificó) y errores exactos de consola.

### Comandos para reproducir (`agent-browser`)
```bash
agent-browser open "<URL>/ruta"
# comandos mínimos reproducibles
```

### Evidencia
![Descripción breve de la evidencia](https://gist.githubusercontent.com/...)

- Archivos involucrados: `src/routes/...:linea`.

---
<sub>Modelo: <Nombre legible del modelo> · Thread T3 Code: `<threadId>`</sub>
```

## 5. Validación Final

- Confirmar que ningún issue duplica uno ya existente.
- Verificar que todas las URLs de imágenes/GIFs devuelvan `HTTP/2 200` (`image/png` o `image/gif`).
- Hacer spot-check con `gh issue view <num> --json body --jq '.body'` en al menos un issue para verificar que el Markdown, el `### Problema para el usuario` y el pie `<sub>` quedaron limpios y sin expansión accidental de shell.
