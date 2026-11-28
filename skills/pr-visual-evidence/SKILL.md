---
name: pr-visual-evidence
description: >-
  Usar siempre que se haga un cambio visual o de UX que vaya a una Pull Request.
  Exige subir evidencia visual a GitHub (capturas de antes y después con los mismos
  datos cuando es un arreglo, con recuadro rojo en el área modificada y apiladas una
  debajo de la otra) junto con el resumen de los tests ejecutados que pasaron.
---

# Evidencia visual en pull requests

Usar esta skill en todo cambio visual, de estilos o de UX antes de dar por lista una pull request. Nunca commitear capturas ni videos al repositorio del proyecto ni usar rutas locales en el cuerpo de la PR.

## Qué capturar

- **Arreglo o cambio sobre una pantalla existente:** capturar el estado **antes** y el estado **después** usando exactamente los mismos datos, la misma ruta, el mismo viewport y el mismo estado de sesión. Tomar la captura de "antes" previo a aplicar el fix o desde la rama base antes de reabrir la pantalla corregida.
- **Pantalla o componente nuevo:** capturar el resultado final en su estado representativo.
- **Flujo interactivo o cambio con movimiento (modales, formularios, scroll automático, redirección de foco, transiciones, animaciones):** grabar videos `.mp4` comparativos de **antes y después** con exactamente los mismos datos y pasos en lugar de fotos estáticas o GIF. Para cambios estáticos alcanza con capturas `.png`.

## Captura y anotación

1. Usar `agent-browser` contra el servidor local o el entorno de preview con viewport fijo (por ejemplo `1280x720`):
   ```bash
   agent-browser set viewport 1280 720
   ```
2. En capturas comparativas de antes y después, dibujar un **recuadro rojo** sobre el elemento o área exacta que cambió usando `ffmpeg`:
   ```bash
   ffmpeg -y -i /tmp/antes.png \
     -vf "drawbox=x=<X>:y=<Y>:w=<W>:h=<H>:color=red@0.95:t=4" \
     /tmp/antes-anotado.png -loglevel error
   ```
   Inspeccionar visualmente cada imagen anotada antes de subirla para verificar que el recuadro coincide con el cambio.
3. Para videos `.mp4`:
   - Posicionar el cursor en un punto neutro antes de `record start --cursor` para que no entre volando desde `(0, 0)`.
   - **Movimiento de mouse fluido:** evitar `agent-browser click` directo (teletransporta el puntero). Calcular el centro del elemento y mover el cursor con `agent-browser mouse move <x> <y> --human --duration 380 --steps 28`, seguido de `mouse down left` y `mouse up left`.
   - **Scroll fluido:** no usar `agent-browser scroll down <px>` (salta de golpe). Animar `scrollTop` del contenedor scrolleable real (por ejemplo `#page` o `document.documentElement`) con `requestAnimationFrame` y curva *ease-in-out* (~650–800 ms), esperando a que termine antes del siguiente paso. Dejar cada elemento dentro del viewport antes de interactuar para evitar auto-scrolls bruscos del navegador.
   - Escribir en inputs con `agent-browser type <selector> --clear --delay 75 "<texto>"` y agregar pausas (`agent-browser wait 700` a `2500`) entre pasos.
   - Recodificar a H.264 compatible con web por debajo de 10 MB:
     ```bash
     ffmpeg -y -i /tmp/evidencia.mp4 \
       -c:v libx264 -pix_fmt yuv420p -crf 24 -preset slow -movflags +faststart \
       /tmp/evidencia-web.mp4 -loglevel error
     ```
     Si el archivo supera los 10 MB, bajar la resolución en pasos de `720p`, `540p`, `480p` hasta `360p` o subir `-crf` hasta entrar debajo del límite.
4. Cerrar siempre el navegador con `agent-browser close` al terminar.

## Subida a GitHub

### Capturas PNG (y fallback de videos)

Subir los archivos a un GitHub Gist secreto vía git y verificar que cada URL devuelva `HTTP/2 200`:

```bash
GIST_URL=$(printf "Evidencia visual PR\n" | gh gist create -f README.md -d "Evidencia visual PR" -)
GIST_ID=$(basename "$GIST_URL")
GH_USER=$(gh api user -q .login)

rm -rf /tmp/gist-evidence
git -c credential.helper='!gh auth git-credential' clone "https://gist.github.com/${GIST_ID}.git" /tmp/gist-evidence
cp /tmp/antes-anotado.png /tmp/despues-anotado.png /tmp/gist-evidence/
git -C /tmp/gist-evidence add .
git -C /tmp/gist-evidence commit -m "Add visual evidence"
git -C /tmp/gist-evidence -c credential.helper='!gh auth git-credential' push
rm -rf /tmp/gist-evidence
```

### Videos MP4 inline

Para reproducción nativa inline en GitHub, subir el `.mp4` a `user-attachments` desde el editor de la PR con `preview_open` (`profileId: "default"`), localizar el `<input type="file">` con `preview_snapshot`, subir el archivo con `preview_act` (`action: "upload"`), copiar la URL `https://github.com/user-attachments/assets/<uuid>` en una línea propia y cerrar la pestaña con `t3_preview_close`.

Si `preview_*` no está disponible o no hay sesión iniciada en GitHub, subir el `.mp4` y una miniatura PNG (`ffmpeg -y -ss 00:00:03 -i /tmp/evidencia-web.mp4 -frames:v 1 /tmp/poster.png`) al Gist secreto y enlazar la miniatura con un link directo al video debajo.

## Formato obligatorio en la pull request

Mostrar las imágenes **una debajo de la otra**. No usar tablas lado a lado porque achican las capturas y dificultan leer el detalle. Incluir además un resumen con los tests y validaciones ejecutados que pasaron.

```markdown
### Evidencia visual

#### Antes
![Estado anterior](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/antes-anotado.png)

#### Después
![Estado corregido](https://gist.githubusercontent.com/<GH_USER>/<GIST_ID>/raw/despues-anotado.png)

### Tests ejecutados
- `<comando de tests o validaciones>`: OK (<resumen breve del resultado>)
```
