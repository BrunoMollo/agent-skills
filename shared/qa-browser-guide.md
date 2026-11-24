# Guía Compartida de QA con `agent-browser`

Referencia compartida para las skills `regresion-qa` y `pr-testing-qa`. Define las herramientas, el método de exploración, la generación/alojamiento de evidencia visual y la estructura estándar de los bugs reportados.

## 1. Pre-checks de Herramientas y Contexto

1. Verificar herramientas y conectividad contra la `<URL>` a testear:
   ```bash
   which agent-browser ffmpeg gh
   gh auth status
   curl -sI "<URL>" | head -n 5
   ```
   - Si `gh` falla por autenticación, ejecutar `gh auth switch`; si vuelve a fallar, frenar e informar al usuario.
2. Obtener el `threadId` actual de T3 Code (si `t3_thread_configure` está disponible, llamarla sin `threadId`) para incluirlo en el pie del reporte.

## 2. Exploración de UI con `agent-browser`

- Abrir `<URL>` con `agent-browser` (iniciar sesión si el usuario pasó credenciales).
- Explorar la sección o funcionalidad objetivo buscando bugs de todo tipo: funcionales, de flujo, de interfaz, responsive, errores de red y errores de consola (`agent-browser errors`).
- **Cerrar siempre el navegador** con `agent-browser close` al terminar.

### Preparación de datos y escenarios de prueba desde el repositorio

Si para reproducir o probar un caso de borde necesitás datos específicos (usuarios, roles, estados intermedios, registros vencidos, etc.), **revisar el repositorio** antes de crear todo a mano por UI:
- Buscar herramientas, consolas o scripts del proyecto que permitan modificar la base de datos o sembrar escenarios directamente (por ejemplo: `php artisan tinker`, seeders/factories, `rails runner`, `manage.py shell`, scripts de Prisma/Drizzle/SQL o comandos de CLI propios del repo).
- **Solo en entornos locales o de desarrollo/testing autorizados** (nunca contra producción).
- Si el escenario creado fue necesario para reproducir un bug, incluir el comando o precondición mínima en la sección de reproducción del reporte.

## 3. Evidencia Visual Alojada en GitHub (Nunca paths locales)

No commitear capturas ni videos en el repositorio del proyecto. Elegir el formato según el tipo de bug:

### A. Bugs interactivos -> Video `.mp4` pausado (preferido sobre GIF)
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

1. **Videos `.mp4` (reproducción inline nativa en GitHub)**:
   - GitHub solo renderiza un reproductor `<video>` inline para URLs `https://github.com/user-attachments/assets/...` subidas desde la interfaz web.
   - Si el navegador integrado de T3 Code (`preview_*` con `profileId: "default"`) está disponible y con sesión iniciada en GitHub:
     1. Abrir el issue o la PR en GitHub con `preview_open` (`profileId: "default"`).
     2. Localizar el `<input type="file">` del editor con `preview_snapshot` y subir `/tmp/bug.mp4` con `preview_act` (`action: "upload"`).
     3. Esperar a que GitHub genere la URL `https://github.com/user-attachments/assets/<uuid>` e incluirla en una línea propia dentro de `### Evidencia`.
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

## 4. Estructura Estándar del Bug Reportado

- **Título / Encabezado del bug** (prioridad **solo** aquí, nunca como sección aparte):
  `[Alta|Media|Baja] <Módulo>: <resumen claro del bug>`
- **Usar siempre `--body-file - <<'EOF'`** (heredoc con comillas simples) al pasar Markdown a `gh` para evitar expansión accidental de backticks en shell.

### Plantilla de bug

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

## 5. Validación Final Común

- Verificar que todas las URLs de imágenes/videos devuelvan `HTTP/2 200` (`image/png`, `video/mp4`, o URL válida de `github.com/user-attachments/assets/...`).
- Hacer spot-check del texto publicado en GitHub para confirmar que el Markdown, el `### Problema para el usuario` y el pie `<sub>` quedaron limpios y sin expansión accidental de shell.
