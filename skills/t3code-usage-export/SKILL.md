---
name: t3code-usage-export
description: >-
  Genera y abre automáticamente en el navegador un dashboard HTML interactivo con el consumo
  de tokens, mensajes, línea de tiempo por hora y costo estimado de T3 Code agrupado por
  proyecto, rama, título del thread, proveedor (Antigravity, Cursor, Codex, Claude) y modelo,
  con soporte para filtrar por rango de fechas y proveedor. Usar cuando el usuario pida ver,
  exportar o analizar consumo, costos o métricas de T3 Code.
---

# T3 Code Usage Dashboard (HTML Interactivo)

Genera un archivo `index.html` autocontenido (sin servidor ni dependencias externas) con el consumo de tokens, línea de tiempo por hora en USD/tokens, cantidad de mensajes de entrada/salida y costo estimado en USD leyendo en modo solo lectura `/Users/bruno/.t3/userdata/statev2.sqlite` y `/Users/bruno/.t3/userdata/usage-model-rates.json`, y lo abre automáticamente en el navegador con `open`.

## Uso

Ejecutar [export_usage.py](./scripts/export_usage.py) con `python3`:

```bash
python3 /Users/bruno/.agents/skills/t3code-usage-export/scripts/export_usage.py \
  --from YYYY-MM-DD \
  --to YYYY-MM-DD \
  --provider antigravity
```

### Parámetros disponibles
* `--from YYYY-MM-DD` *(opcional)*: fecha de inicio inclusiva en hora local (`-03:00`). También acepta ISO completo. Si se omite, incluye desde el inicio del historial.
* `--to YYYY-MM-DD` *(opcional)*: fecha de fin inclusiva (hasta `23:59:59` hora local `-03:00`). Si se omite, incluye hasta el momento actual.
* `--provider NOMBRE` *(opcional)*: filtra por uno o más proveedores (`antigravity`, `cursor`, `codex`, `claude`). Acepta valores separados por coma o repetir el flag. Si se omite, incluye todos.
* `--out PATH` *(opcional)*: ruta del `.html` a generar. Si se omite, se guarda en la carpeta temporal del sistema (`/tmp/t3code-usage-dashboard/index.html`).
* `--no-open` *(opcional)*: evita abrir automáticamente el archivo con `open`.
* `--db PATH` *(opcional)*: ruta a `statev2.sqlite` (default: `/Users/bruno/.t3/userdata/statev2.sqlite`).
* `--rates PATH` *(opcional)*: ruta a `usage-model-rates.json` (default: `/Users/bruno/.t3/userdata/usage-model-rates.json`).
* `--tz-offset HOURS` *(opcional)*: offset horario local en horas (default: `-3`).

## Procedimiento para el agente

1. Interpretar el rango de fechas pedido por el usuario (por ejemplo: *"esta semana"*, *"últimos 7 días"*, *"noviembre"*, *"del 20 al 23"*) y convertirlo a `--from YYYY-MM-DD` y `--to YYYY-MM-DD` usando la fecha actual. Si el usuario no especifica fechas, correr sin `--from`/`--to`.
2. Si el usuario pide un proveedor específico (por ejemplo, *"solo Antigravity"*), pasar `--provider antigravity`.
3. Ejecutar `python3 /Users/bruno/.agents/skills/t3code-usage-export/scripts/export_usage.py ...`. El script genera el `index.html` en la carpeta temporal y lo abre automáticamente en el navegador con `open`.
4. Verificar que el comando finalizó con código 0 y responder al usuario con:
   * El link clickeable al `index.html` generado.
   * El rango de fechas y proveedor aplicado.
   * El resumen (total de mensajes, tokens totales y costo estimado en USD).

## Secciones del Dashboard

1. **Filtros interactivos**: Proveedor (cuando hay más de uno), Proyecto, Modelo, pills de Fecha, buscador de threads/ramas y botón para restaurar threads omitidos.
2. **KPIs**: Costo Estimado (USD), Tokens Totales (% cache hit), Mensajes (In / Out), **Tool Calls** (total y promedio por thread) y Ahorro por Cache.
3. **Listado interactivo de Threads** (con pestañas `Listado de Threads`, `Por Rama` y `Tarifas Referencia`):
   * Checkbox por thread (y selector maestro) para **omitir o incluir threads del total**, recalculando en vivo los KPIs, gráficos y fila de totales incluidos sin perder el thread de vista.
   * Columna ordenable de **Tool Calls** por thread y por rama.
4. **Línea de Tiempo por Hora**: consumo en USD/hora, Tokens/hora o Tool calls/hora con pico resaltado, tooltips detallados y zoom a 24 h al seleccionar una fecha.
5. **Costo por Proyecto y Rama** (clic para filtrar todo el dashboard) y **Consumo Diario** apilado por modelo.
6. **Composición de Tokens** (cacheado, no cacheado, output, reasoning) y **Distribución por Modelo** (donut).
