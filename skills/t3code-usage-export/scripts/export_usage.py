from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_DB = "/Users/bruno/.t3/userdata/statev2.sqlite"
DEFAULT_RATES = "/Users/bruno/.t3/userdata/usage-model-rates.json"

# Fallback pricing per 1M tokens: (input_uncached, cached_read, cache_creation, output)
FALLBACK_PRICING: dict[str, tuple[float, float, float, float]] = {
    "gemini-4-neon": (3.00, 0.15, 0.00, 15.00),
    "gemini-4-argon": (2.00, 0.10, 0.00, 10.00),
    "claude-opus-5-5": (4.00, 0.20, 5.00, 20.00),
    "grok-4.7": (2.00, 0.50, 0.00, 6.00),
    "composer-2.5": (0.50, 0.20, 0.00, 2.50),  # Cursor Standard Mode
}

PROVIDER_LABELS = {
    "antigravity": "Antigravity",
    "cursor": "Cursor",
    "codex": "Codex",
    "claude": "Claude",
}


def human_model_name(model_id: str | None) -> str:
    if not model_id:
        return "(desconocido)"
    known = {
        "gemini-4-neon": "Gemini 4 Neon",
        "gemini-4-argon": "Gemini 4 Argon",
        "claude-opus-5-5": "Claude Opus 5.5",
        "grok-4.7": "Grok 4.7",
        "composer-2.5": "Composer 2.5",
    }
    return known.get(model_id, model_id)


def load_rates_doc(rates_path: str) -> dict:
    p = Path(rates_path)
    if not p.exists():
        return {}
    try:
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("document", data) if isinstance(data, dict) else {}
    except Exception:
        return {}


def resolve_pricing(model_id: str | None, rates_doc: dict) -> tuple[float, float, float, float, str]:
    """Return (input_per_1m, cached_per_1m, cache_create_per_1m, output_per_1m, source)."""
    if not model_id:
        return (0.0, 0.0, 0.0, 0.0, "sin tarifa")

    key_lower = model_id.lower()
    preferred_prefixes = ("gemini/", "anthropic.", "anthropic/", "xai/", "openai/", "")
    candidates = []
    for k, v in rates_doc.items():
        if not isinstance(v, dict) or "input_cost_per_token" not in v:
            continue
        kl = k.lower()
        if kl == key_lower or kl.endswith("/" + key_lower) or kl.endswith("." + key_lower):
            rank = next((i for i, pref in enumerate(preferred_prefixes) if kl.startswith(pref)), 99)
            candidates.append((rank, k, v))

    if candidates:
        candidates.sort(key=lambda x: x[0])
        _, matched_key, entry = candidates[0]
        p_in = float(entry.get("input_cost_per_token", 0.0)) * 1e6
        p_cac = float(entry.get("cache_read_input_token_cost", 0.0)) * 1e6
        p_ccr = float(entry.get("cache_creation_input_token_cost", 0.0)) * 1e6
        p_out = float(entry.get("output_cost_per_token", 0.0)) * 1e6
        return (p_in, p_cac, p_ccr, p_out, f"usage-model-rates.json ({matched_key})")

    if key_lower in FALLBACK_PRICING:
        p_in, p_cac, p_ccr, p_out = FALLBACK_PRICING[key_lower]
        return (p_in, p_cac, p_ccr, p_out, "tarifa referencia local")

    return (0.0, 0.0, 0.0, 0.0, "sin tarifa")


def parse_date_bound(value: str, is_end: bool, local_tz: timezone) -> str:
    """Convert YYYY-MM-DD or ISO string into UTC ISO-8601 string with Z suffix."""
    s = value.strip()
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        dt = datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=local_tz)
        if is_end:
            dt = dt.replace(hour=23, minute=59, second=59, microsecond=999000)
    else:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=local_tz)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__PAGE_TITLE__</title>
<style>
  *, *::before, *::after { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif);
    color: var(--foreground, #e5e7eb);
    -webkit-font-smoothing: antialiased;
  }
  body.standalone {
    background: #0b0f17;
    color: #e5e7eb;
    padding: 24px 20px 48px;
  }
  .dash {
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  body.standalone .dash {
    max-width: 1160px;
    margin: 0 auto;
  }
  .standalone-header {
    display: none;
    justify-content: space-between;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 2px;
  }
  body.standalone .standalone-header { display: flex; }
  .standalone-header h1 {
    margin: 0;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #f9fafb;
  }
  .standalone-header .meta {
    font-size: 12px;
    color: #9ca3af;
  }

  /* Filter bar */
  .filters {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    background: var(--card, #111827);
    border: 1px solid var(--border, #1f2937);
    border-radius: var(--radius, 10px);
    padding: 12px 14px;
  }
  .filter-group {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .filter-label {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted-foreground, #9ca3af);
  }
  select, input[type="search"] {
    background: var(--secondary, #1f2937);
    color: var(--foreground, #f3f4f6);
    border: 1px solid var(--border, #374151);
    border-radius: 6px;
    padding: 5px 9px;
    font-size: 12.5px;
    font-family: inherit;
    outline: none;
  }
  select:focus, input[type="search"]:focus {
    border-color: var(--primary, #6366f1);
  }
  input[type="search"] {
    min-width: 150px;
    flex: 1;
  }
  .pills {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
  }
  .pill {
    background: var(--secondary, #1f2937);
    color: var(--muted-foreground, #9ca3af);
    border: 1px solid var(--border, #374151);
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 12px;
    cursor: pointer;
    transition: all 0.15s ease;
    font-family: inherit;
  }
  .pill:hover {
    color: var(--foreground, #f9fafb);
    border-color: var(--primary, #6366f1);
  }
  .pill.active {
    background: var(--primary, #6366f1);
    color: var(--primary-foreground, #ffffff);
    border-color: var(--primary, #6366f1);
    font-weight: 600;
  }
  .btn-reset {
    margin-left: auto;
    background: transparent;
    color: var(--muted-foreground, #9ca3af);
    border: 1px solid var(--border, #374151);
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    cursor: pointer;
    font-family: inherit;
  }
  .btn-reset:hover {
    color: var(--foreground, #f9fafb);
    border-color: var(--foreground, #9ca3af);
  }

  /* KPI cards */
  .kpis {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 10px;
  }
  @media (max-width: 820px) {
    .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  .kpi {
    background: var(--card, #111827);
    border: 1px solid var(--border, #1f2937);
    border-radius: var(--radius, 10px);
    padding: 14px 16px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  .kpi-title {
    font-size: 11.5px;
    font-weight: 600;
    color: var(--muted-foreground, #9ca3af);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .kpi-val {
    font-size: 22px;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
    color: var(--foreground, #f9fafb);
  }
  .kpi-val.accent { color: var(--chart-1, #60a5fa); }
  .kpi-val.tools { color: var(--chart-2, #a78bfa); }
  .kpi-val.success { color: var(--success, #34d399); }
  .kpi-sub {
    font-size: 11.5px;
    color: var(--muted-foreground, #9ca3af);
    font-variant-numeric: tabular-nums;
  }

  /* Grid panels */
  .grid-2 {
    display: grid;
    grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
    gap: 12px;
  }
  .grid-2.equal {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }
  @media (max-width: 680px) {
    .grid-2, .grid-2.equal { grid-template-columns: minmax(0, 1fr); }
  }
  .panel {
    background: var(--card, #111827);
    border: 1px solid var(--border, #1f2937);
    border-radius: var(--radius, 10px);
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    min-width: 0;
  }
  .panel-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .panel-title {
    font-size: 13.5px;
    font-weight: 600;
    color: var(--foreground, #f3f4f6);
  }
  .panel-sub {
    font-size: 11.5px;
    color: var(--muted-foreground, #9ca3af);
  }

  /* Horizontal bar list */
  .hbar-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    height: 248px;
    overflow-y: auto;
    padding-right: 4px;
  }
  .hbar-row {
    display: flex;
    flex-direction: column;
    gap: 3px;
    cursor: pointer;
    padding: 4px 6px;
    border-radius: 6px;
    transition: background 0.12s ease;
  }
  .hbar-row:hover { background: var(--secondary, rgba(255,255,255,0.05)); }
  .hbar-row.selected {
    background: var(--accent-surface, rgba(99,102,241,0.16));
    outline: 1px solid var(--primary, #6366f1);
  }
  .hbar-meta {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    font-size: 12px;
  }
  .hbar-name {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    font-weight: 500;
  }
  .hbar-proj {
    color: var(--muted-foreground, #9ca3af);
    font-size: 11px;
    margin-right: 4px;
  }
  .hbar-num {
    font-family: var(--font-mono, ui-monospace, SFMono-Regular, monospace);
    font-size: 11.5px;
    white-space: nowrap;
    color: var(--foreground, #f3f4f6);
  }
  .hbar-track {
    height: 7px;
    border-radius: 999px;
    background: var(--secondary, #1f2937);
    overflow: hidden;
  }
  .hbar-fill {
    height: 100%;
    border-radius: 999px;
    background: var(--chart-1, #60a5fa);
    transition: width 0.25s ease;
  }

  /* Charts */
  .chart-box {
    width: 100%;
    height: 210px;
    position: relative;
  }
  .chart-box.timeline-box {
    height: 220px;
  }
  .chart-box svg {
    width: 100%;
    height: 100%;
    display: block;
  }

  /* Token stacked bar */
  .stack-bar {
    height: 18px;
    border-radius: 6px;
    overflow: hidden;
    display: flex;
    background: var(--secondary, #1f2937);
  }
  .stack-seg {
    height: 100%;
    transition: width 0.25s ease;
  }
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: 10px 16px;
    font-size: 12px;
  }
  .legend-item {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
  }
  .legend-val {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 11.5px;
    color: var(--muted-foreground, #9ca3af);
  }

  /* Donut + model list */
  .donut-wrap {
    display: flex;
    align-items: center;
    gap: 14px;
    height: 150px;
  }
  .donut-svg {
    width: 108px;
    height: 108px;
    flex-shrink: 0;
  }
  .model-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
    flex: 1;
    min-width: 0;
  }
  .model-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    font-size: 12px;
  }
  .model-left {
    display: flex;
    align-items: center;
    gap: 6px;
    min-width: 0;
  }
  .model-name {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    font-weight: 500;
  }
  .model-right {
    text-align: right;
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 11.5px;
    white-space: nowrap;
    flex-shrink: 0;
  }
  .model-pct {
    display: block;
    font-size: 10.5px;
    color: var(--muted-foreground, #9ca3af);
  }

  /* Tabs + Table */
  .tabs {
    display: flex;
    gap: 4px;
    border-bottom: 1px solid var(--border, #1f2937);
    padding-bottom: 8px;
  }
  .tab {
    background: transparent;
    border: none;
    color: var(--muted-foreground, #9ca3af);
    padding: 5px 11px;
    border-radius: 6px;
    font-size: 12.5px;
    font-weight: 500;
    cursor: pointer;
    font-family: inherit;
  }
  .tab:hover { color: var(--foreground, #f3f4f6); }
  .tab.active {
    background: var(--secondary, #1f2937);
    color: var(--foreground, #ffffff);
    font-weight: 600;
  }
  .table-wrap {
    width: 100%;
    overflow-x: auto;
    max-height: 440px;
    overflow-y: auto;
  }
  .table-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .btn-chip {
    background: var(--secondary, #1f2937);
    color: var(--foreground, #f3f4f6);
    border: 1px solid var(--border, #374151);
    border-radius: 999px;
    padding: 3px 10px;
    font-size: 11.5px;
    font-weight: 500;
    cursor: pointer;
    font-family: inherit;
    transition: all 0.12s ease;
  }
  .btn-chip:hover {
    border-color: var(--primary, #6366f1);
    color: var(--foreground, #ffffff);
  }
  .btn-chip.warn {
    border-color: rgba(251, 191, 36, 0.45);
    color: var(--warning, #fbbf24);
    background: rgba(251, 191, 36, 0.08);
  }
  .btn-chip.warn:hover {
    border-color: var(--warning, #fbbf24);
    background: rgba(251, 191, 36, 0.16);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }
  th {
    position: sticky;
    top: 0;
    z-index: 2;
    background: var(--card, #111827);
    color: var(--muted-foreground, #9ca3af);
    font-weight: 600;
    text-align: left;
    padding: 8px 8px;
    border-bottom: 1px solid var(--border, #1f2937);
    white-space: nowrap;
    cursor: pointer;
    user-select: none;
  }
  th.chk-col, td.chk-col {
    width: 34px;
    text-align: center;
    cursor: default;
    padding-left: 6px;
    padding-right: 4px;
  }
  input[type="checkbox"].thread-chk {
    width: 15px;
    height: 15px;
    accent-color: var(--primary, #6366f1);
    cursor: pointer;
    vertical-align: middle;
  }
  th:hover { color: var(--foreground, #f9fafb); }
  th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
  td {
    padding: 7px 8px;
    border-bottom: 1px solid var(--border, rgba(255,255,255,0.06));
    vertical-align: middle;
  }
  tbody tr:hover td {
    background: var(--secondary, rgba(255,255,255,0.03));
  }
  tbody tr.omitted td {
    opacity: 0.46;
  }
  tbody tr.omitted td.chk-col {
    opacity: 1;
  }
  tbody tr.omitted .thread-title-text {
    text-decoration: line-through;
  }
  .badge-omitted {
    display: inline-block;
    margin-left: 6px;
    padding: 1px 6px;
    border-radius: 999px;
    font-size: 10px;
    font-weight: 600;
    background: rgba(251, 191, 36, 0.14);
    color: var(--warning, #fbbf24);
    vertical-align: middle;
  }
  tfoot td {
    position: sticky;
    bottom: 0;
    z-index: 2;
    background: var(--card, #111827);
    border-top: 1px solid var(--border, #374151);
    border-bottom: none;
    font-weight: 600;
    color: var(--foreground, #f9fafb);
    padding: 8px 8px;
  }
  .mono {
    font-family: var(--font-mono, ui-monospace, SFMono-Regular, monospace);
    font-size: 11.5px;
  }
  .badge {
    display: inline-block;
    padding: 2px 7px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 500;
    background: var(--secondary, #1f2937);
    color: var(--foreground, #e5e7eb);
    white-space: nowrap;
  }
  .badge-branch {
    font-family: var(--font-mono, ui-monospace, monospace);
    font-size: 11px;
    color: var(--chart-2, #38bdf8);
  }
  .tooltip {
    position: fixed;
    pointer-events: none;
    z-index: 999;
    background: var(--popover, #1f2937);
    color: var(--popover-foreground, #f9fafb);
    border: 1px solid var(--border, #374151);
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 12px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.35);
    opacity: 0;
    transition: opacity 0.1s ease;
    max-width: 280px;
  }
  .empty {
    padding: 28px;
    text-align: center;
    color: var(--muted-foreground, #9ca3af);
    font-size: 13px;
  }
</style>
</head>
<body>
<div class="dash">
  <div class="standalone-header">
    <h1>__PAGE_TITLE__</h1>
    <div class="meta">__META_SUBTITLE__</div>
  </div>

  <div class="filters">
    <div class="filter-group" id="fg-provider" style="display:none">
      <span class="filter-label">Proveedor</span>
      <select id="f-provider"></select>
    </div>
    <div class="filter-group">
      <span class="filter-label">Proyecto</span>
      <select id="f-project"></select>
    </div>
    <div class="filter-group">
      <span class="filter-label">Modelo</span>
      <select id="f-model"></select>
    </div>
    <div class="filter-group">
      <span class="filter-label">Fecha</span>
      <div class="pills" id="f-dates"></div>
    </div>
    <input type="search" id="f-search" placeholder="Buscar thread o rama..." />
    <button class="btn-chip warn" id="btn-restore-omitted" style="display:none" title="Volver a incluir todos los threads omitidos"></button>
    <button class="btn-reset" id="btn-reset" title="Limpiar filtros y omitidos">Limpiar</button>
  </div>

  <div class="kpis" id="kpis"></div>

  <div class="panel">
    <div class="panel-head">
      <div class="tabs" id="tabs">
        <button class="tab active" data-tab="threads">Listado de Threads</button>
        <button class="tab" data-tab="branches">Por Rama</button>
        <button class="tab" data-tab="rates">Tarifas Referencia</button>
      </div>
      <div class="table-actions">
        <button class="btn-chip warn" id="table-restore-omitted" style="display:none"></button>
        <div class="panel-sub" id="table-count"></div>
      </div>
    </div>
    <div class="table-wrap" id="table-wrap"></div>
  </div>

  <div class="panel">
    <div class="panel-head">
      <div>
        <div class="panel-title">Línea de Tiempo por Hora</div>
        <div class="panel-sub" id="timeline-sub">Hora local (__TZ_LABEL__)</div>
      </div>
      <div class="pills">
        <button class="pill active" data-metric="cost" id="tl-cost">USD / hora</button>
        <button class="pill" data-metric="tot" id="tl-tot">Tokens / hora</button>
        <button class="pill" data-metric="tc" id="tl-tc">Tools / hora</button>
      </div>
    </div>
    <div class="chart-box timeline-box" id="timeline-chart"></div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <div class="panel-head">
        <div>
          <div class="panel-title">Costo por Proyecto y Rama</div>
          <div class="panel-sub" id="branch-hint">Clic en una rama para filtrar</div>
        </div>
        <div class="pills">
          <button class="pill active" data-metric="cost" id="m-cost">USD</button>
          <button class="pill" data-metric="tot" id="m-tot">Tokens</button>
          <button class="pill" data-metric="tc" id="m-tc">Tools</button>
        </div>
      </div>
      <div class="hbar-list" id="branch-bars"></div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <div>
          <div class="panel-title">Consumo Diario</div>
          <div class="panel-sub">Hora local (__TZ_LABEL__)</div>
        </div>
      </div>
      <div class="chart-box" id="daily-chart"></div>
      <div class="legend" id="daily-legend"></div>
    </div>
  </div>

  <div class="grid-2 equal">
    <div class="panel">
      <div class="panel-head">
        <div class="panel-title">Composición de Tokens</div>
        <div class="panel-sub" id="cache-ratio"></div>
      </div>
      <div class="stack-bar" id="token-stack"></div>
      <div class="legend" id="token-legend"></div>
    </div>

    <div class="panel">
      <div class="panel-head">
        <div class="panel-title">Distribución por Modelo</div>
        <div class="panel-sub">Por costo estimado</div>
      </div>
      <div class="donut-wrap">
        <svg class="donut-svg" viewBox="0 0 120 120" id="model-donut"></svg>
        <div class="model-list" id="model-list"></div>
      </div>
    </div>
  </div>
</div>

<div class="tooltip" id="tooltip"></div>

<script>
(function() {
  const rootBg = getComputedStyle(document.documentElement).getPropertyValue('--background').trim();
  if (!rootBg) document.body.classList.add('standalone');
})();

const RAW = __DATA_JSON__;
const RUNS = RAW.runs;
const RATES = RAW.rates;

const COLORS = [
  'var(--chart-1, #60a5fa)',
  'var(--chart-2, #a78bfa)',
  'var(--chart-3, #34d399)',
  'var(--chart-4, #fbbf24)',
  'var(--chart-5, #f87171)',
  'var(--chart-6, #38bdf8)',
];
const MODEL_NAMES = [...new Set(RUNS.map(r => r.model))].sort();
const MODEL_COLOR = Object.fromEntries(MODEL_NAMES.map((m, i) => [m, COLORS[i % COLORS.length]]));
const PROVIDER_NAMES = [...new Set(RUNS.map(r => r.provider))].sort();

const state = {
  provider: 'ALL',
  project: 'ALL',
  model: 'ALL',
  date: 'ALL',
  branchKey: null,
  search: '',
  metric: 'cost',
  tab: 'threads',
  sortCol: 'cost',
  sortDir: -1,
};

const fmtUSD = v => '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fmtInt = v => Math.round(v).toLocaleString('en-US');
const fmtCompact = v => {
  if (v >= 1e9) return (v / 1e9).toFixed(2) + 'B';
  if (v >= 1e6) return (v / 1e6).toFixed(2) + 'M';
  if (v >= 1e3) return (v / 1e3).toFixed(1) + 'K';
  return String(Math.round(v));
};
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

const tooltip = document.getElementById('tooltip');
function showTip(e, html) {
  tooltip.innerHTML = html;
  tooltip.style.opacity = '1';
  const pad = 12;
  let x = e.clientX + pad, y = e.clientY + pad;
  if (x + 260 > window.innerWidth) x = e.clientX - 260;
  if (y + 110 > window.innerHeight) y = e.clientY - 100;
  tooltip.style.left = x + 'px';
  tooltip.style.top = y + 'px';
}
function hideTip() { tooltip.style.opacity = '0'; }

function initControls() {
  const provSel = document.getElementById('f-provider');
  if (PROVIDER_NAMES.length > 1) {
    document.getElementById('fg-provider').style.display = 'flex';
    provSel.innerHTML = '<option value="ALL">Todos (' + PROVIDER_NAMES.length + ')</option>' +
      PROVIDER_NAMES.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('');
    provSel.onchange = () => { state.provider = provSel.value; state.branchKey = null; render(); };
  }

  const projSel = document.getElementById('f-project');
  const projects = [...new Set(RUNS.map(r => r.project))].sort();
  projSel.innerHTML = '<option value="ALL">Todos (' + projects.length + ')</option>' +
    projects.map(p => `<option value="${esc(p)}">${esc(p)}</option>`).join('');
  projSel.onchange = () => { state.project = projSel.value; state.branchKey = null; render(); };

  const modSel = document.getElementById('f-model');
  modSel.innerHTML = '<option value="ALL">Todos (' + MODEL_NAMES.length + ')</option>' +
    MODEL_NAMES.map(m => `<option value="${esc(m)}">${esc(m)}</option>`).join('');
  modSel.onchange = () => { state.model = modSel.value; render(); };

  const dates = [...new Set(RUNS.map(r => r.date))].sort();
  const dateWrap = document.getElementById('f-dates');
  const makePill = (val, label) => {
    const b = document.createElement('button');
    b.className = 'pill' + (state.date === val ? ' active' : '');
    b.textContent = label;
    b.onclick = () => {
      state.date = val;
      dateWrap.querySelectorAll('.pill').forEach(el => el.classList.remove('active'));
      b.classList.add('active');
      render();
    };
    return b;
  };
  dateWrap.appendChild(makePill('ALL', 'Todo'));
  dates.forEach(d => dateWrap.appendChild(makePill(d, d.slice(5))));

  const searchEl = document.getElementById('f-search');
  searchEl.oninput = () => { state.search = searchEl.value.trim().toLowerCase(); render(); };

  document.getElementById('btn-reset').onclick = () => {
    state.provider = 'ALL'; state.project = 'ALL'; state.model = 'ALL'; state.date = 'ALL';
    state.branchKey = null; state.search = '';
    if (provSel) provSel.value = 'ALL';
    projSel.value = 'ALL'; modSel.value = 'ALL'; searchEl.value = '';
    dateWrap.querySelectorAll('.pill').forEach((el, idx) => el.classList.toggle('active', idx === 0));
    render();
  };

  const setMetric = metric => {
    state.metric = metric;
    ['m-cost', 'tl-cost'].forEach(id => document.getElementById(id).classList.toggle('active', state.metric === 'cost'));
    ['m-tot', 'tl-tot'].forEach(id => document.getElementById(id).classList.toggle('active', state.metric === 'tot'));
    render();
  };
  ['m-cost', 'm-tot', 'tl-cost', 'tl-tot'].forEach(id => {
    const el = document.getElementById(id);
    el.onclick = () => setMetric(el.dataset.metric);
  });

  document.querySelectorAll('#tabs .tab').forEach(btn => {
    btn.onclick = () => {
      state.tab = btn.dataset.tab;
      document.querySelectorAll('#tabs .tab').forEach(t => t.classList.toggle('active', t === btn));
      renderTable(getFilteredRuns());
    };
  });
}

function getFilteredRuns(ignoreBranch = false) {
  return RUNS.filter(r => {
    if (state.provider !== 'ALL' && r.provider !== state.provider) return false;
    if (state.project !== 'ALL' && r.project !== state.project) return false;
    if (state.model !== 'ALL' && r.model !== state.model) return false;
    if (state.date !== 'ALL' && r.date !== state.date) return false;
    if (!ignoreBranch && state.branchKey && `${r.project}|||${r.branch}` !== state.branchKey) return false;
    if (state.search) {
      const hay = `${r.provider} ${r.project} ${r.branch} ${r.title} ${r.model}`.toLowerCase();
      if (!hay.includes(state.search)) return false;
    }
    return true;
  });
}

function renderKPIs(runs) {
  const cost = runs.reduce((s, r) => s + r.cost, 0);
  const tot = runs.reduce((s, r) => s + r.tot, 0);
  const cac = runs.reduce((s, r) => s + r.cac, 0);
  const inp = runs.reduce((s, r) => s + r.unc + r.cac, 0);
  const uMsgs = new Set(runs.map(r => r.u_mid).filter(Boolean)).size || runs.length;
  const aMsgs = runs.reduce((s, r) => s + r.a_m, 0);
  const threads = new Set(runs.map(r => r.tid)).size;
  const cachePct = inp > 0 ? (cac / inp * 100) : 0;

  let saved = 0;
  for (const r of runs) {
    const rt = RATES[r.model];
    if (rt && r.cac > 0) saved += (r.cac * Math.max(rt.in - rt.cached, 0)) / 1e6;
  }

  const avgCost = uMsgs > 0 ? cost / uMsgs : 0;
  document.getElementById('kpis').innerHTML = `
    <div class="kpi">
      <div class="kpi-title">Costo Estimado</div>
      <div class="kpi-val accent">${fmtUSD(cost)}</div>
      <div class="kpi-sub">${fmtUSD(avgCost)} prom. / msg entrada</div>
    </div>
    <div class="kpi">
      <div class="kpi-title">Tokens Totales</div>
      <div class="kpi-val">${fmtCompact(tot)}</div>
      <div class="kpi-sub">${cachePct.toFixed(1)}% cache hit en input</div>
    </div>
    <div class="kpi">
      <div class="kpi-title">Mensajes (In / Out)</div>
      <div class="kpi-val">${fmtInt(uMsgs)} / ${fmtInt(aMsgs)}</div>
      <div class="kpi-sub">${threads} threads · ${runs.length} runs</div>
    </div>
    <div class="kpi">
      <div class="kpi-title">Ahorro por Cache</div>
      <div class="kpi-val success">${fmtUSD(saved)}</div>
      <div class="kpi-sub">${fmtCompact(cac)} tokens cacheados</div>
    </div>
  `;
}

function renderTimeline(runs) {
  const box = document.getElementById('timeline-chart');
  const sub = document.getElementById('timeline-sub');
  if (!runs.length) {
    sub.textContent = 'Sin datos para los filtros actuales';
    box.innerHTML = '<div class="empty">Sin datos para los filtros actuales</div>';
    return;
  }

  const bucketMap = new Map();
  for (const r of runs) {
    const hk = r.ts.slice(0, 13);
    if (!bucketMap.has(hk)) bucketMap.set(hk, { hk, cost: 0, tot: 0, runs: 0, models: {} });
    const b = bucketMap.get(hk);
    b.cost += r.cost;
    b.tot += r.tot;
    b.runs += 1;
    b.models[r.model] = (b.models[r.model] || 0) + (state.metric === 'cost' ? r.cost : r.tot);
  }

  const parseHk = hk => {
    const [d, h] = hk.split(' ');
    const [Y, M, D] = d.split('-').map(Number);
    return Date.UTC(Y, M - 1, D, Number(h));
  };
  const fmtHk = ms => {
    const dt = new Date(ms);
    const pad = n => String(n).padStart(2, '0');
    return `${dt.getUTCFullYear()}-${pad(dt.getUTCMonth() + 1)}-${pad(dt.getUTCDate())} ${pad(dt.getUTCHours())}`;
  };

  const keys = [...bucketMap.keys()].sort();
  let startMs = parseHk(keys[0]);
  let endMs = parseHk(keys[keys.length - 1]);
  if (state.date !== 'ALL') {
    startMs = parseHk(`${state.date} 00`);
    endMs = parseHk(`${state.date} 23`);
  }

  const slots = [];
  for (let ms = startMs; ms <= endMs; ms += 3600 * 1000) {
    const hk = fmtHk(ms);
    slots.push(bucketMap.get(hk) || { hk, cost: 0, tot: 0, runs: 0, models: {} });
  }

  const vals = slots.map(s => state.metric === 'cost' ? s.cost : s.tot);
  const maxVal = Math.max(...vals, state.metric === 'cost' ? 0.1 : 1000);
  const peakIdx = vals.indexOf(Math.max(...vals));
  const peak = slots[peakIdx];
  sub.textContent = `Pico: ${peak.hk.slice(5)}:00 (${fmtUSD(peak.cost)} · ${fmtCompact(peak.tot)} tokens · ${peak.runs} runs)`;

  const W = 700, H = 215, padL = 50, padR = 16, padT = 18, padB = 30;
  const chartW = W - padL - padR, chartH = H - padT - padB;
  const n = slots.length;
  const xFor = i => padL + (n === 1 ? chartW / 2 : (i / (n - 1)) * chartW);
  const yFor = v => padT + chartH - (v / maxVal) * chartH;

  const lineColor = state.metric === 'cost' ? 'var(--chart-1, #60a5fa)' : 'var(--chart-3, #34d399)';
  let svg = `<svg viewBox="0 0 ${W} ${H}">
    <defs>
      <linearGradient id="tlGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="${lineColor}" stop-opacity="0.32" />
        <stop offset="100%" stop-color="${lineColor}" stop-opacity="0.02" />
      </linearGradient>
    </defs>`;

  for (let i = 0; i <= 4; i++) {
    const y = padT + chartH - (chartH * i / 4);
    const val = maxVal * i / 4;
    const lbl = state.metric === 'cost' ? '$' + (val >= 10 ? val.toFixed(0) : val.toFixed(1)) : fmtCompact(val);
    svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border, #1f2937)" stroke-dasharray="2,3" />`;
    svg += `<text x="${padL - 7}" y="${y + 3.5}" text-anchor="end" fill="var(--muted-foreground, #9ca3af)" font-size="10">${lbl}</text>`;
  }

  let prevDay = slots[0].hk.slice(0, 10);
  for (let i = 1; i < n; i++) {
    const curDay = slots[i].hk.slice(0, 10);
    if (curDay !== prevDay) {
      const x = xFor(i);
      svg += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${padT + chartH}" stroke="var(--border, #374151)" stroke-dasharray="3,3" />`;
      prevDay = curDay;
    }
  }

  const pts = slots.map((s, i) => [xFor(i), yFor(vals[i])]);
  const lineD = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
  const areaD = `${lineD} L${pts[pts.length - 1][0].toFixed(1)},${(padT + chartH).toFixed(1)} L${pts[0][0].toFixed(1)},${(padT + chartH).toFixed(1)} Z`;
  svg += `<path d="${areaD}" fill="url(#tlGrad)" />`;
  svg += `<path d="${lineD}" fill="none" stroke="${lineColor}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />`;

  slots.forEach((s, i) => {
    if (vals[i] > 0) {
      const [x, y] = pts[i];
      const isPeak = i === peakIdx;
      svg += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${isPeak ? 4 : 2.5}" fill="${lineColor}" stroke="var(--card, #111827)" stroke-width="1.2" />`;
    }
  });

  const step = Math.max(1, Math.ceil(n / 8));
  for (let i = 0; i < n; i += step) {
    const x = xFor(i);
    const lbl = state.date !== 'ALL' ? `${slots[i].hk.slice(11)}h` : `${slots[i].hk.slice(5, 10)} ${slots[i].hk.slice(11)}h`;
    svg += `<text x="${x.toFixed(1)}" y="${H - 8}" text-anchor="middle" fill="var(--muted-foreground, #9ca3af)" font-size="10">${lbl}</text>`;
  }

  const hitW = n > 1 ? chartW / (n - 1) : chartW;
  slots.forEach((s, i) => {
    const x = xFor(i) - hitW / 2;
    svg += `<rect class="tl-hit" data-idx="${i}" x="${Math.max(padL, x).toFixed(1)}" y="${padT}" width="${hitW.toFixed(1)}" height="${chartH}" fill="transparent" style="cursor:crosshair" />`;
  });

  svg += '</svg>';
  box.innerHTML = svg;

  box.querySelectorAll('.tl-hit').forEach(el => {
    const s = slots[Number(el.dataset.idx)];
    el.onmousemove = e => {
      const modLines = Object.entries(s.models)
        .sort((a, b) => b[1] - a[1])
        .map(([m, v]) => `${esc(m)}: <b>${state.metric === 'cost' ? fmtUSD(v) : fmtCompact(v)}</b>`)
        .join('<br>');
      showTip(e, `<strong>${s.hk}:00 – ${s.hk.slice(11)}:59</strong><br>Costo: <b>${fmtUSD(s.cost)}</b><br>Tokens: <b>${fmtInt(s.tot)}</b><br>Runs: ${s.runs}${modLines ? '<br>' + modLines : ''}`);
    };
    el.onmouseleave = hideTip;
  });
}

function renderBranches() {
  const runs = getFilteredRuns(true);
  const map = new Map();
  for (const r of runs) {
    const k = `${r.project}|||${r.branch}`;
    if (!map.has(k)) map.set(k, { key: k, project: r.project, branch: r.branch, cost: 0, tot: 0, threads: new Set() });
    const g = map.get(k);
    g.cost += r.cost; g.tot += r.tot; g.threads.add(r.tid);
  }
  const items = [...map.values()].sort((a, b) => b[state.metric] - a[state.metric]);
  const maxVal = items.length ? Math.max(...items.map(i => i[state.metric])) : 1;
  const wrap = document.getElementById('branch-bars');
  document.getElementById('branch-hint').textContent = state.branchKey
    ? 'Rama seleccionada — clic nuevamente para quitar filtro'
    : 'Clic en una rama para filtrar todo el dashboard';

  if (!items.length) {
    wrap.innerHTML = '<div class="empty">Sin datos para los filtros actuales</div>';
    return;
  }
  wrap.innerHTML = items.map(it => {
    const pct = maxVal > 0 ? (it[state.metric] / maxVal * 100) : 0;
    const valStr = state.metric === 'cost' ? fmtUSD(it.cost) : fmtCompact(it.tot);
    const sel = state.branchKey === it.key ? ' selected' : '';
    return `
      <div class="hbar-row${sel}" data-key="${esc(it.key)}">
        <div class="hbar-meta">
          <div class="hbar-name"><span class="hbar-proj">${esc(it.project)}</span>${esc(it.branch)}</div>
          <div class="hbar-num">${valStr}</div>
        </div>
        <div class="hbar-track"><div class="hbar-fill" style="width:${Math.max(pct, 1.5)}%"></div></div>
      </div>`;
  }).join('');

  wrap.querySelectorAll('.hbar-row').forEach(row => {
    const key = row.dataset.key;
    const it = map.get(key);
    row.onclick = () => {
      state.branchKey = state.branchKey === key ? null : key;
      render();
    };
    row.onmousemove = e => showTip(e, `<strong>${esc(it.project)}</strong> / ${esc(it.branch)}<br>Costo: <b>${fmtUSD(it.cost)}</b><br>Tokens: <b>${fmtInt(it.tot)}</b><br>Threads: ${it.threads.size}`);
    row.onmouseleave = hideTip;
  });
}

function renderDaily(runs) {
  const dates = [...new Set(RUNS.map(r => r.date))].sort();
  const byDate = new Map(dates.map(d => [d, Object.fromEntries(MODEL_NAMES.map(m => [m, 0]))]));
  for (const r of runs) {
    byDate.get(r.date)[r.model] += state.metric === 'cost' ? r.cost : r.tot;
  }
  const totals = dates.map(d => MODEL_NAMES.reduce((s, m) => s + byDate.get(d)[m], 0));
  const maxY = Math.max(...totals, 0.01);

  const W = 320, H = 200, padL = 42, padR = 12, padT = 18, padB = 26;
  const chartW = W - padL - padR, chartH = H - padT - padB;
  const barW = Math.min(48, chartW / Math.max(dates.length, 1) * 0.56);

  let svg = `<svg viewBox="0 0 ${W} ${H}">`;
  for (let i = 0; i <= 4; i++) {
    const y = padT + chartH - (chartH * i / 4);
    const val = maxY * i / 4;
    const lbl = state.metric === 'cost' ? '$' + val.toFixed(0) : fmtCompact(val);
    svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--border, #1f2937)" stroke-dasharray="2,3" />`;
    svg += `<text x="${padL - 6}" y="${y + 3.5}" text-anchor="end" fill="var(--muted-foreground, #9ca3af)" font-size="10">${lbl}</text>`;
  }

  dates.forEach((d, idx) => {
    const cx = padL + (chartW / dates.length) * (idx + 0.5);
    let yCursor = padT + chartH;
    const totalDay = totals[idx];
    MODEL_NAMES.forEach(m => {
      const v = byDate.get(d)[m];
      if (v <= 0) return;
      const h = (v / maxY) * chartH;
      yCursor -= h;
      svg += `<rect class="day-bar" data-date="${d}" data-model="${esc(m)}" data-val="${v}" x="${cx - barW / 2}" y="${yCursor}" width="${barW}" height="${Math.max(h, 1.5)}" rx="3" fill="${MODEL_COLOR[m]}" />`;
    });
    const topLbl = state.metric === 'cost' ? fmtUSD(totalDay) : fmtCompact(totalDay);
    if (totalDay > 0) {
      svg += `<text x="${cx}" y="${Math.max(yCursor - 5, 11)}" text-anchor="middle" fill="var(--foreground, #e5e7eb)" font-size="10.5" font-weight="600">${topLbl}</text>`;
    }
    svg += `<text x="${cx}" y="${H - 8}" text-anchor="middle" fill="var(--muted-foreground, #9ca3af)" font-size="10.5">${d.slice(5)}</text>`;
  });
  svg += '</svg>';

  const box = document.getElementById('daily-chart');
  box.innerHTML = svg;
  box.querySelectorAll('.day-bar').forEach(el => {
    el.style.cursor = 'pointer';
    el.onmousemove = e => {
      const v = Number(el.dataset.val);
      const valStr = state.metric === 'cost' ? fmtUSD(v) : fmtInt(v) + ' tokens';
      showTip(e, `<strong>${el.dataset.date}</strong><br>${esc(el.dataset.model)}: <b>${valStr}</b>`);
    };
    el.onmouseleave = hideTip;
  });

  document.getElementById('daily-legend').innerHTML = MODEL_NAMES.map(m =>
    `<div class="legend-item"><span class="dot" style="background:${MODEL_COLOR[m]}"></span><span>${esc(m)}</span></div>`
  ).join('');
}

function renderTokens(runs) {
  const cac = runs.reduce((s, r) => s + r.cac, 0);
  const unc = runs.reduce((s, r) => s + r.unc, 0);
  const out = runs.reduce((s, r) => s + r.out, 0);
  const reas = runs.reduce((s, r) => s + r.reas, 0);
  const total = cac + unc + out || 1;

  const segs = [
    { label: 'Input Cacheado', val: cac, color: 'var(--chart-3, #34d399)' },
    { label: 'Input No Cacheado', val: unc, color: 'var(--chart-1, #60a5fa)' },
    { label: 'Output', val: out, color: 'var(--chart-2, #a78bfa)' },
  ];
  document.getElementById('cache-ratio').textContent =
    `${((cac / Math.max(cac + unc, 1)) * 100).toFixed(1)}% del input fue cacheado`;

  document.getElementById('token-stack').innerHTML = segs.map(s =>
    `<div class="stack-seg" style="width:${(s.val / total * 100).toFixed(2)}%;background:${s.color}" title="${s.label}: ${fmtInt(s.val)}"></div>`
  ).join('');

  document.getElementById('token-legend').innerHTML = segs.map(s =>
    `<div class="legend-item">
      <span class="dot" style="background:${s.color}"></span>
      <span>${s.label}</span>
      <span class="legend-val">${fmtCompact(s.val)} (${(s.val / total * 100).toFixed(1)}%)</span>
    </div>`
  ).join('') + (reas > 0 ? `<div class="legend-item"><span class="dot" style="background:var(--chart-4, #fbbf24)"></span><span>Reasoning</span><span class="legend-val">${fmtCompact(reas)}</span></div>` : '');
}

function renderModels(runs) {
  const map = new Map(MODEL_NAMES.map(m => [m, { model: m, cost: 0, tot: 0 }]));
  for (const r of runs) {
    const g = map.get(r.model);
    g.cost += r.cost; g.tot += r.tot;
  }
  const items = [...map.values()].filter(i => i.cost > 0 || i.tot > 0).sort((a, b) => b.cost - a.cost);
  const totalCost = items.reduce((s, i) => s + i.cost, 0) || 1;

  const R = 44, C = 2 * Math.PI * R;
  let offset = 0;
  let circles = `<circle cx="60" cy="60" r="${R}" fill="none" stroke="var(--secondary, #1f2937)" stroke-width="16" />`;
  items.forEach(it => {
    const frac = it.cost / totalCost;
    const dash = frac * C;
    circles += `<circle cx="60" cy="60" r="${R}" fill="none" stroke="${MODEL_COLOR[it.model]}" stroke-width="16"
      stroke-dasharray="${dash} ${C - dash}" stroke-dashoffset="${-offset}" transform="rotate(-90 60 60)" />`;
    offset += dash;
  });
  circles += `<text x="60" y="57" text-anchor="middle" fill="var(--foreground, #f9fafb)" font-size="13" font-weight="700">${fmtUSD(totalCost === 1 && !items.length ? 0 : totalCost)}</text>`;
  circles += `<text x="60" y="71" text-anchor="middle" fill="var(--muted-foreground, #9ca3af)" font-size="9">Total USD</text>`;
  document.getElementById('model-donut').innerHTML = circles;

  document.getElementById('model-list').innerHTML = items.length ? items.map(it => {
    const pct = (it.cost / totalCost * 100).toFixed(1);
    return `
      <div class="model-row">
        <div class="model-left">
          <span class="dot" style="background:${MODEL_COLOR[it.model]}"></span>
          <span class="model-name">${esc(it.model)}</span>
        </div>
        <div class="model-right">${fmtUSD(it.cost)}<span class="model-pct">${pct}%</span></div>
      </div>`;
  }).join('') : '<div class="empty">Sin modelos</div>';
}

function renderTable(runs) {
  const wrap = document.getElementById('table-wrap');
  const countEl = document.getElementById('table-count');

  if (state.tab === 'rates') {
    const entries = Object.entries(RATES).sort((a, b) => a[0].localeCompare(b[0]));
    countEl.textContent = `${entries.length} modelos`;
    wrap.innerHTML = `
      <table>
        <thead><tr>
          <th>Modelo</th><th>ID SQLite</th>
          <th class="num">Input / 1M</th><th class="num">Cache / 1M</th>
          <th class="num">Cache Create / 1M</th><th class="num">Output / 1M</th><th>Fuente</th>
        </tr></thead>
        <tbody>
          ${entries.map(([name, r]) => `<tr>
            <td><strong>${esc(name)}</strong></td>
            <td class="mono">${esc(r.id)}</td>
            <td class="num mono">${fmtUSD(r.in)}</td>
            <td class="num mono">${fmtUSD(r.cached)}</td>
            <td class="num mono">${fmtUSD(r.ccr)}</td>
            <td class="num mono">${fmtUSD(r.out)}</td>
            <td style="color:var(--muted-foreground,#9ca3af)">${esc(r.src)}</td>
          </tr>`).join('')}
        </tbody>
      </table>`;
    return;
  }

  let rows = [];
  if (state.tab === 'threads') {
    const map = new Map();
    for (const r of runs) {
      const k = `${r.tid}|||${r.provider}|||${r.model}`;
      if (!map.has(k)) map.set(k, {
        provider: r.provider, project: r.project, branch: r.branch, title: r.title, model: r.model,
        uSet: new Set(), a_m: 0, unc: 0, cac: 0, out: 0, tot: 0, cost: 0, last: r.ts
      });
      const g = map.get(k);
      if (r.u_mid) g.uSet.add(r.u_mid);
      g.a_m += r.a_m; g.unc += r.unc; g.cac += r.cac; g.out += r.out; g.tot += r.tot; g.cost += r.cost;
      if (r.ts > g.last) g.last = r.ts;
    }
    rows = [...map.values()].map(g => ({ ...g, u_m: g.uSet.size || 1 }));
  } else {
    const map = new Map();
    for (const r of runs) {
      const k = `${r.project}|||${r.branch}`;
      if (!map.has(k)) map.set(k, {
        project: r.project, branch: r.branch, threads: new Set(), models: new Set(),
        uSet: new Set(), a_m: 0, tot: 0, cost: 0, last: r.ts
      });
      const g = map.get(k);
      g.threads.add(r.tid); g.models.add(r.model);
      if (r.u_mid) g.uSet.add(r.u_mid);
      g.a_m += r.a_m; g.tot += r.tot; g.cost += r.cost;
      if (r.ts > g.last) g.last = r.ts;
    }
    rows = [...map.values()].map(g => ({
      ...g, threadCount: g.threads.size, modelStr: [...g.models].sort().join(', '), u_m: g.uSet.size || 1
    }));
  }

  rows.sort((a, b) => {
    const va = a[state.sortCol], vb = b[state.sortCol];
    if (typeof va === 'string') return va.localeCompare(vb) * state.sortDir;
    return ((va || 0) - (vb || 0)) * state.sortDir;
  });

  countEl.textContent = `${rows.length} filas`;
  if (!rows.length) {
    wrap.innerHTML = '<div class="empty">Sin registros para los filtros actuales</div>';
    return;
  }

  const arrow = col => state.sortCol === col ? (state.sortDir === -1 ? ' ↓' : ' ↑') : '';
  const showProv = PROVIDER_NAMES.length > 1;

  if (state.tab === 'threads') {
    wrap.innerHTML = `
      <table>
        <thead><tr>
          <th data-col="project">Proyecto${arrow('project')}</th>
          <th data-col="branch">Rama${arrow('branch')}</th>
          <th data-col="title">Thread${arrow('title')}</th>
          ${showProv ? `<th data-col="provider">Proveedor${arrow('provider')}</th>` : ''}
          <th data-col="model">Modelo${arrow('model')}</th>
          <th class="num" data-col="u_m">Msgs${arrow('u_m')}</th>
          <th class="num" data-col="tot">Tokens${arrow('tot')}</th>
          <th class="num" data-col="cost">Costo USD${arrow('cost')}</th>
          <th class="num" data-col="last">Última Act.${arrow('last')}</th>
        </tr></thead>
        <tbody>
          ${rows.map(r => `<tr>
            <td>${esc(r.project)}</td>
            <td><span class="badge-branch">${esc(r.branch)}</span></td>
            <td>${esc(r.title)}</td>
            ${showProv ? `<td><span class="badge">${esc(r.provider)}</span></td>` : ''}
            <td><span class="badge">${esc(r.model)}</span></td>
            <td class="num mono">${r.u_m}/${r.a_m}</td>
            <td class="num mono">${fmtCompact(r.tot)}</td>
            <td class="num mono"><strong>${fmtUSD(r.cost)}</strong></td>
            <td class="num mono" style="color:var(--muted-foreground,#9ca3af)">${r.last.slice(5)}</td>
          </tr>`).join('')}
        </tbody>
      </table>`;
  } else {
    wrap.innerHTML = `
      <table>
        <thead><tr>
          <th data-col="project">Proyecto${arrow('project')}</th>
          <th data-col="branch">Rama${arrow('branch')}</th>
          <th class="num" data-col="threadCount">Threads${arrow('threadCount')}</th>
          <th data-col="modelStr">Modelos${arrow('modelStr')}</th>
          <th class="num" data-col="u_m">Msgs${arrow('u_m')}</th>
          <th class="num" data-col="tot">Tokens${arrow('tot')}</th>
          <th class="num" data-col="cost">Costo USD${arrow('cost')}</th>
        </tr></thead>
        <tbody>
          ${rows.map(r => `<tr>
            <td>${esc(r.project)}</td>
            <td><span class="badge-branch">${esc(r.branch)}</span></td>
            <td class="num mono">${r.threadCount}</td>
            <td><span class="badge">${esc(r.modelStr)}</span></td>
            <td class="num mono">${r.u_m}/${r.a_m}</td>
            <td class="num mono">${fmtCompact(r.tot)}</td>
            <td class="num mono"><strong>${fmtUSD(r.cost)}</strong></td>
          </tr>`).join('')}
        </tbody>
      </table>`;
  }

  wrap.querySelectorAll('th[data-col]').forEach(th => {
    th.onclick = () => {
      const col = th.dataset.col;
      if (state.sortCol === col) state.sortDir *= -1;
      else { state.sortCol = col; state.sortDir = -1; }
      renderTable(runs);
    };
  });
}

function render() {
  const runs = getFilteredRuns();
  renderKPIs(runs);
  renderTimeline(runs);
  renderBranches();
  renderDaily(runs);
  renderTokens(runs);
  renderModels(runs);
  renderTable(runs);
}

initControls();
render();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Generar y abrir dashboard HTML interactivo de consumo de T3 Code.")
    parser.add_argument("--from", dest="date_from", default=None, help="Fecha inicio inclusiva (YYYY-MM-DD o ISO)")
    parser.add_argument("--to", dest="date_to", default=None, help="Fecha fin inclusiva (YYYY-MM-DD o ISO)")
    parser.add_argument(
        "--provider",
        dest="providers",
        action="append",
        default=None,
        help="Filtrar por proveedor (ej. antigravity, cursor, codex, claude). Acepta valores separados por coma o repetir el flag.",
    )
    parser.add_argument("--out", dest="out_path", default=None, help="Ruta de salida del archivo .html")
    parser.add_argument("--no-open", dest="no_open", action="store_true", help="No abrir automáticamente con el comando open")
    parser.add_argument("--db", dest="db_path", default=DEFAULT_DB, help="Ruta a statev2.sqlite")
    parser.add_argument("--rates", dest="rates_path", default=DEFAULT_RATES, help="Ruta a usage-model-rates.json")
    parser.add_argument("--tz-offset", dest="tz_offset", type=int, default=-3, help="Offset horario local (default -3)")
    args = parser.parse_args()

    local_tz = timezone(timedelta(hours=args.tz_offset))
    tz_label = f"{args.tz_offset:+03d}:00"

    provider_filters: list[str] = []
    if args.providers:
        for item in args.providers:
            for p in item.split(","):
                p_norm = p.strip().lower()
                if p_norm and p_norm not in provider_filters:
                    provider_filters.append(p_norm)

    where_clauses = []
    params: list[str] = []
    if args.date_from:
        where_clauses.append("r.requested_at >= ?")
        params.append(parse_date_bound(args.date_from, is_end=False, local_tz=local_tz))
    if args.date_to:
        where_clauses.append("r.requested_at <= ?")
        params.append(parse_date_bound(args.date_to, is_end=True, local_tz=local_tz))
    if provider_filters:
        placeholders = ", ".join("?" for _ in provider_filters)
        where_clauses.append(f"LOWER(r.provider) IN ({placeholders})")
        params.extend(provider_filters)

    run_where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    if args.out_path:
        out_path = Path(args.out_path).expanduser().resolve()
    else:
        tmp_dir = Path(tempfile.gettempdir()) / "t3code-usage-dashboard"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        out_path = tmp_dir / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rates_doc = load_rates_doc(args.rates_path)

    conn = sqlite3.connect(f"file:{args.db_path}?mode=ro", uri=True)
    cur = conn.cursor()

    query_runs = f"""
    WITH run_tokens AS (
      SELECT
        r.run_id,
        r.thread_id,
        r.ordinal,
        r.provider,
        json_extract(r.payload_json, '$.modelSelection.model') AS model,
        json_extract(r.payload_json, '$.userMessageId') AS user_msg_id,
        r.requested_at,
        r.completed_at,
        COALESCE(SUM(COALESCE(json_extract(pt.payload_json, '$.turnTokenUsage.inputTokens'), 0)), 0) AS inp,
        COALESCE(SUM(COALESCE(json_extract(pt.payload_json, '$.turnTokenUsage.cachedInputTokens'), 0)), 0) AS cached,
        COALESCE(SUM(COALESCE(json_extract(pt.payload_json, '$.turnTokenUsage.cacheCreationTokens'), 0)), 0) AS cache_create,
        COALESCE(SUM(COALESCE(json_extract(pt.payload_json, '$.turnTokenUsage.outputTokens'), 0)), 0) AS outp,
        COALESCE(SUM(COALESCE(json_extract(pt.payload_json, '$.turnTokenUsage.reasoningTokens'), 0)), 0) AS reas
      FROM orchestration_v2_projection_runs r
      LEFT JOIN orchestration_v2_projection_provider_turns pt
        ON pt.thread_id = r.thread_id AND pt.ordinal = r.ordinal
      {run_where_sql}
      GROUP BY r.run_id
    ),
    run_asst_msgs AS (
      SELECT run_id, COUNT(*) AS asst_msgs
      FROM orchestration_v2_projection_messages
      WHERE role = 'assistant' AND run_id IS NOT NULL
      GROUP BY run_id
    )
    SELECT
      COALESCE(p.title, t.project_id) AS project,
      COALESCE(json_extract(t.payload_json, '$.branch'), '(sin rama)') AS branch,
      COALESCE(t.title, '(sin título)') AS thread_title,
      t.thread_id,
      rt.provider,
      rt.model,
      rt.user_msg_id,
      COALESCE(ram.asst_msgs, 0) AS asst_msgs,
      rt.inp,
      rt.cached,
      rt.cache_create,
      rt.outp,
      rt.reas,
      rt.requested_at
    FROM run_tokens rt
    JOIN orchestration_v2_projection_threads t ON t.thread_id = rt.thread_id
    LEFT JOIN projection_projects p ON p.project_id = t.project_id
    LEFT JOIN run_asst_msgs ram ON ram.run_id = rt.run_id
    WHERE t.deleted_at IS NULL
    ORDER BY rt.requested_at ASC
    """

    rows = cur.execute(query_runs, params).fetchall()
    conn.close()

    runs = []
    rates_used: dict[str, dict] = {}
    grand_u_ids: set[str] = set()
    grand_a = 0
    grand_tok = 0
    grand_cost = 0.0

    for proj, br, title, tid, prov, mod, u_mid, a_m, inp, cac, ccr, outp, reas, req_at in rows:
        unc = max(inp - cac, 0)
        tot = inp + outp
        p_in, p_cac, p_ccr, p_out, src = resolve_pricing(mod, rates_doc)
        mod_lbl = human_model_name(mod)
        prov_lbl = PROVIDER_LABELS.get(prov, prov or "(desconocido)")
        if mod:
            rates_used[mod_lbl] = {"id": mod, "in": p_in, "cached": p_cac, "ccr": p_ccr, "out": p_out, "src": src}
        cost = (unc * p_in + cac * p_cac + ccr * p_ccr + outp * p_out) / 1e6
        dt_local = datetime.fromisoformat(req_at.replace("Z", "+00:00")).astimezone(local_tz)

        if u_mid:
            grand_u_ids.add(u_mid)
        grand_a += a_m
        grand_tok += tot
        grand_cost += cost

        runs.append({
            "provider": prov_lbl,
            "project": proj,
            "branch": br,
            "title": title,
            "tid": tid,
            "model": mod_lbl,
            "date": dt_local.strftime("%Y-%m-%d"),
            "ts": dt_local.strftime("%Y-%m-%d %H:%M"),
            "u_mid": u_mid,
            "a_m": a_m,
            "unc": unc,
            "cac": cac,
            "ccr": ccr,
            "out": outp,
            "reas": reas,
            "tot": tot,
            "cost": round(cost, 6),
        })

    prov_title = ", ".join(PROVIDER_LABELS.get(p, p) for p in provider_filters) if provider_filters else "Todos los proveedores"
    page_title = f"Consumo T3 Code — {prov_title}" if provider_filters else "Consumo T3 Code — Dashboard Interactivo"
    rango = f"{args.date_from or 'inicio'} -> {args.date_to or 'hoy'}"
    meta_sub = f"Rango ({tz_label}): {rango} · {prov_title}"

    data_json = json.dumps({"runs": runs, "rates": rates_used}, ensure_ascii=False)
    html = (
        HTML_TEMPLATE
        .replace("__PAGE_TITLE__", page_title)
        .replace("__META_SUBTITLE__", meta_sub)
        .replace("__TZ_LABEL__", tz_label)
        .replace("__DATA_JSON__", data_json)
    )
    out_path.write_text(html, encoding="utf-8")

    opened = False
    if not args.no_open:
        if sys.platform == "darwin":
            subprocess.run(["open", str(out_path)], check=False)
            opened = True

    grand_u = len(grand_u_ids) or len(runs)
    print(f"OK: {out_path}")
    print(f"Rango ({tz_label}): {rango} | Proveedor: {prov_title}")
    print(f"Totales: {grand_u} msgs in / {grand_a} msgs out | {grand_tok:,} tokens | ${grand_cost:,.4f} USD")
    if opened:
        print("Abierto automáticamente en el navegador con `open`.")


if __name__ == "__main__":
    main()
