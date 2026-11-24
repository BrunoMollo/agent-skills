---
name: qa-agent-browser-issues
disable-model-invocation: true
description: >-
  SOLO usar cuando el usuario invoque o pida explícitamente esta skill. Ejecuta QA exploratorio
  con agent-browser sobre la URL y sección que indique el usuario, genera evidencia visual
  (videos MP4 con pausas claras subidos a GitHub user-attachments para reproducción inline y PNGs
  anotados con ffmpeg drawbox, con fallback a GitHub Gist), evita duplicados y crea issues
  estandarizados en GitHub con gh CLI. Nunca activar de forma automática.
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

### A. Bugs interactivos -> Video `.mp4` pausado con `agent-browser record` y `ffmpeg` (preferido sobre GIF)
- Incluir pausas explícitas (`agent-browser wait 700`..`2500`) entre pasos y sobre el estado del bug para que el video se entienda con claridad.
- Codificar a H.264 compatible web (`libx264`, `yuv420p`, `-movflags +faststart`) verificando que pese **menos de 10 MB** (límite de GitHub).
- Si supera 10 MB, bajar progresivamente la resolución (`720p` → `540p` → `480p` → hasta `360p`) y/o subir `-crf` hasta entrar debajo de 10 MB:
```bash
agent-browser set viewport 1280 720
agent-browser record start /tmp/bug.webm
# ... pasos de reproducción con pausas claras (agent-browser wait) ...
agent-browser record stop

ffmpeg -y -i /tmp/bug.webm \
  -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow -movflags +faststart \
  /tmp/bug.mp4 -loglevel error
# Si supera 10 MB: re-codificar con -vf "scale=-2:480" (o hasta -vf "scale=-2:360") y -crf 28
```

### B. Bugs estáticos / visuales -> PNG anotado con `ffmpeg drawbox`
```bash
ffmpeg -y -i input.png \
  -vf "drawbox=x=<X>:y=<Y>:w=<W>:h=<H>:color=red@0.95:t=4" \
  output-annotated.png -loglevel error
```
- Convención de colores: **rojo** para el defecto principal, **naranja** para defectos secundarios o zonas vacías, **verde** para el contexto/selección que dispara el bug.
- **Inspeccionar visualmente** el PNG anotado antes de subirlo para confirmar alineación exacta.

### C. Subida de evidencia a GitHub (`user-attachments` para MP4 inline, Gist para PNG / fallback)
No commitear capturas ni videos en el repositorio del proyecto.

1. **Videos `.mp4` (reproducción inline nativa en GitHub)**:
   - GitHub solo renderiza un reproductor `<video>` inline para URLs `https://github.com/user-attachments/assets/...` subidas desde la interfaz web.
   - Si el navegador integrado de T3 Code (`preview_*` con `profileId: "default"`) está disponible y con sesión iniciada en GitHub:
     1. Abrir el issue recién creado (o la pantalla de nuevo issue del repo) con `preview_open` (`profileId: "default"`).
     2. Localizar el `<input type="file">` del editor con `preview_snapshot` y subir `/tmp/bug.mp4` con `preview_act` (`action: "upload"`).
     3. Esperar a que GitHub genere la URL `https://github.com/user-attachments/assets/<uuid>` e incluirla en una línea propia dentro de `### Evidencia` del issue (actualizándolo con `gh issue edit <num> --body-file -` si ya fue creado).
     4. Cerrar la pestaña con `t3_preview_close`.
   - **Fallback si `preview_*` no está disponible o no hay sesión en GitHub**: subir el `.mp4` junto con una miniatura PNG (`ffmpeg -y -ss 00:00:03 -i /tmp/bug.mp4 -frames:v 1 /tmp/bug-poster.png`) al GitHub Gist secreto y enlazarlos como `[![Ver video (MP4)](<raw_url_poster>)](<raw_url_mp4>)`.

2. **Screenshots `.png` (y fallback de videos) en GitHub Gist secreto**:
```bash
GIST_URL=$(printf "QA assets\n" | gh gist create -f README.md -d "QA screenshots/videos" -)
GIST_ID=$(basename "$GIST_URL")
git -c credential.helper='!gh auth git-credential' clone "https://gist.github.com/${GIST_ID}.git" /tmp/qa-gist
cp <archivos> /tmp/qa-gist/
(cd /tmp/qa-gist && git add . && git commit -m "Add QA media" && git -c credential.helper='!gh auth git-credential' push)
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
- Verificar que todas las URLs de imágenes/videos devuelvan `HTTP/2 200` (`image/png`, `video/mp4`, o URL válida de `github.com/user-attachments/assets/...`).
- Hacer spot-check con `gh issue view <num> --json body --jq '.body'` en al menos un issue para verificar que el Markdown, el `### Problema para el usuario` y el pie `<sub>` quedaron limpios y sin expansión accidental de shell.
