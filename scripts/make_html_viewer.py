#!/usr/bin/env python
"""Genera una página HTML para recorrer los diagramas de la OLTP (los mismos SVG de diagrams/):
mover arrastrando, acercar con rueda o pellizco, buscar una tabla y resaltar sus relaciones.

    python scripts/make_html_viewer.py
      -> docs/diagrama_interactivo.html        (documento completo: se abre con doble clic o se envía)
      -> <ruta opcional>                        (fragmento para publicar como artifact, si se pasa como argumento)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIAG = ROOT / "diagrams"

VIEWS = [  # (id, archivo, etiqueta)
    ("general", "oltp_00_vision_general", "Vista general"),
    ("completo", "oltp_99_completo", "Completo, con todas las columnas"),
    ("sales", "oltp_05_Sales", "Esquema Sales"),
    ("production", "oltp_03_Production", "Esquema Production"),
    ("person", "oltp_02_Person", "Esquema Person"),
    ("purchasing", "oltp_04_Purchasing", "Esquema Purchasing"),
    ("humanresources", "oltp_01_HumanResources", "Esquema HumanResources"),
    ("dbo", "oltp_06_dbo", "Esquema dbo"),
]


def clean_svg(path: Path, prefix: str, label: str) -> str:
    s = path.read_text(encoding="utf-8")
    s = re.sub(r"<\?xml[^>]*\?>", "", s)
    s = re.sub(r"<!DOCTYPE.*?>", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r'<svg width="[^"]*" height="[^"]*"', f'<svg preserveAspectRatio="xMidYMid meet" role="img" aria-label="{label}"', s, count=1)
    s = re.sub(r'(<g id="graph0" class="graph"[^>]*>)\s*<title>.*?</title>', r"\1", s, count=1, flags=re.S)
    s = re.sub(r' id="([^"]+)"', lambda m: f' id="{prefix}-{m.group(1)}"', s)
    return s.strip()


PAGE = r"""<title>Diagrama AdventureWorks2025</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@500&display=swap">
<style>
/* Layout: barra de control compacta arriba; debajo, el diagrama como una hoja blanca sobre la mesa, a pantalla completa */
:root {
  --bg: #e9ebef;          /* mesa */
  --panel: #fbfbfc;       /* barra */
  --fg: #15171c;
  --muted: #5a606d;
  --line: #d3d7de;
  --field: #ffffff;
  --accent: #c8102e;      /* rojo Univalle: selección y foco */
  --accent-ink: #ffffff;
  --paper: #ffffff;       /* la hoja del diagrama es blanca en ambos temas */
  --paper-ink: #15171c;
  --paper-muted: #5a606d;
  --paper-line: #d3d7de;
  --font-ui: "IBM Plex Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-data: "IBM Plex Mono", ui-monospace, Menlo, Consolas, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #101216; --panel: #181b21; --fg: #eceef2; --muted: #a2a8b5; --line: #2c313b; --field: #20242c;
    --accent: #ff5a6b; --accent-ink: #15171c; color-scheme: dark;
  }
}
:root[data-theme="dark"] {
  --bg: #101216; --panel: #181b21; --fg: #eceef2; --muted: #a2a8b5; --line: #2c313b; --field: #20242c;
  --accent: #ff5a6b; --accent-ink: #15171c; color-scheme: dark;
}
html, body { height: 100%; }
body {
  margin: 0; background: var(--bg); color: var(--fg); font: 14px/1.45 var(--font-ui);
  display: flex; flex-direction: column; overflow: hidden;
}
header {
  display: flex; flex-wrap: wrap; align-items: center; gap: 10px 18px;
  padding-block: 10px; padding-inline: 16px; background: var(--panel); border-bottom: 1px solid var(--line);
}
.brand { min-width: 0; margin-right: auto; }
.brand h1 { margin: 0; font-size: 16px; font-weight: 600; letter-spacing: -0.01em; text-wrap: balance; }
.brand p { margin: 0; font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }
.controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; min-width: 0; }
label.field { display: flex; flex-direction: column; gap: 2px; font-size: 11px; color: var(--muted); letter-spacing: 0.04em; text-transform: uppercase; }
select, input {
  font: 14px var(--font-ui); color: var(--fg); background: var(--field); border: 1px solid var(--line);
  border-radius: 6px; padding: 6px 9px; min-width: 0;
}
input { font-family: var(--font-data); font-size: 13px; width: 15rem; max-width: 60vw; }
select:focus-visible, input:focus-visible, button:focus-visible, .stage:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
main { flex: 1; min-height: 0; display: flex; padding-block: 12px 16px; padding-inline: 16px; }
.stage {
  position: relative; flex: 1; min-width: 0; background: var(--paper); color: var(--paper-ink);
  border: 1px solid var(--line); border-radius: 8px; overflow: hidden; touch-action: none; cursor: grab;
}
.stage.dragging { cursor: grabbing; }
.view { position: absolute; inset: 0; }
.view svg { width: 100%; height: 100%; display: block; user-select: none; -webkit-user-select: none; }
.view svg g.node { cursor: pointer; }
.view svg.dim g.node:not(.on):not(.near), .view svg.dim g.edge:not(.on) { opacity: 0.14; }
.view svg g.node.on { filter: drop-shadow(0 0 3px var(--accent)) drop-shadow(0 0 1px var(--accent)); }
.view svg g.edge.on path { stroke: var(--accent); stroke-width: 2.4px; }
.view svg g.edge.on polygon, .view svg g.edge.on polyline { stroke: var(--accent); fill: var(--accent); }

.zoombar { position: absolute; right: 12px; bottom: 12px; display: flex; flex-direction: column; gap: 6px; }
.zoombar button, .chip button {
  font: 600 15px var(--font-ui); width: 36px; height: 36px; border-radius: 8px; cursor: pointer;
  color: var(--paper-ink); background: var(--paper); border: 1px solid var(--paper-line); box-shadow: 0 1px 3px rgba(21, 23, 28, 0.12);
}
.zoombar button:hover, .chip button:hover { border-color: var(--accent); color: var(--accent); }
.zoombar .fit { font-size: 11px; font-weight: 600; letter-spacing: 0.02em; }
.chip {
  position: absolute; left: 12px; top: 12px; max-width: calc(100% - 24px); display: flex; align-items: center; gap: 10px;
  background: var(--paper); color: var(--paper-ink); border: 1px solid var(--accent); border-radius: 8px;
  padding: 6px 6px 6px 12px; box-shadow: 0 2px 8px rgba(21, 23, 28, 0.12);
}
.chip b { font-family: var(--font-data); font-weight: 500; }
.chip span { color: var(--paper-muted); font-size: 13px; }
.chip button { width: 28px; height: 28px; font-size: 13px; }
details.legend {
  position: absolute; left: 12px; bottom: 12px; max-width: min(23rem, calc(100% - 80px));
  background: var(--paper); color: var(--paper-ink); border: 1px solid var(--paper-line); border-radius: 8px;
  padding: 8px 12px; font-size: 12.5px; box-shadow: 0 1px 3px rgba(21, 23, 28, 0.1);
}
details.legend summary { cursor: pointer; font-weight: 600; }
details.legend ul { margin: 6px 0 2px; padding-left: 0; list-style: none; display: grid; gap: 3px; }
details.legend .sw { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; vertical-align: -1px; }
.schemas { display: flex; flex-wrap: wrap; gap: 4px 12px; margin: 6px 0 2px; }
.muted { color: var(--paper-muted); }
.notfound { color: var(--accent); font-size: 12px; min-height: 1em; }
@media (max-width: 640px) {
  input { width: 100%; max-width: none; }
  .controls { width: 100%; }
  label.field { flex: 1 1 100%; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
</style>

<header>
  <div class="brand">
    <h1>AdventureWorks2025 · Modelo relacional</h1>
    <p>Base operacional (OLTP) · 6 esquemas · 71 tablas · 486 columnas · 90 llaves foráneas</p>
  </div>
  <div class="controls">
    <label class="field" for="view">Diagrama
      <select id="view">__OPTIONS__</select>
    </label>
    <label class="field" for="search">Buscar tabla
      <input id="search" list="tables" placeholder="p. ej. SalesOrderHeader" autocomplete="off" spellcheck="false">
    </label>
    <datalist id="tables"></datalist>
    <span class="notfound" id="notfound" aria-live="polite"></span>
  </div>
</header>

<main>
  <div class="stage" id="stage" tabindex="0" aria-label="Diagrama. Arrastra para moverte, usa la rueda o los botones para acercar.">
    __VIEWS__
    <div class="chip" id="chip" hidden>
      <div><b id="chipName"></b> <span id="chipInfo"></span></div>
      <button type="button" id="chipClose" aria-label="Quitar selección">✕</button>
    </div>
    <details class="legend" id="legend" open>
      <summary>Cómo leer el diagrama</summary>
      <ul>
        <li>Cada caja es una tabla; el color indica su esquema.</li>
        <li>Cada línea es una llave foránea. La pata de gallo queda del lado de muchos y la barra del lado de uno.</li>
        <li><b>PK</b> llave primaria · <b>FK</b> llave foránea · <b>NN</b> no admite nulos.</li>
        <li class="muted">Arrastra para moverte, usa la rueda o pellizca para acercar, y haz clic en una tabla para ver sus relaciones.</li>
      </ul>
      <div class="schemas">
        <span><i class="sw" style="background:#2471a3"></i>Sales</span>
        <span><i class="sw" style="background:#1e8449"></i>Production</span>
        <span><i class="sw" style="background:#8e44ad"></i>Person</span>
        <span><i class="sw" style="background:#d68910"></i>Purchasing</span>
        <span><i class="sw" style="background:#c0392b"></i>HumanResources</span>
        <span><i class="sw" style="background:#5d6d7e"></i>dbo</span>
      </div>
    </details>
    <div class="zoombar">
      <button type="button" id="zin" aria-label="Acercar">+</button>
      <button type="button" id="zout" aria-label="Alejar">−</button>
      <button type="button" id="zfit" class="fit" aria-label="Ver el diagrama completo">Todo</button>
    </div>
  </div>
</main>

<script>
(() => {
  const stage = document.getElementById('stage');
  const views = [...stage.querySelectorAll('.view')];
  const select = document.getElementById('view');
  const search = document.getElementById('search');
  const datalist = document.getElementById('tables');
  const notfound = document.getElementById('notfound');
  const chip = document.getElementById('chip');
  const state = new Map();

  const nameOf = id => id.replace('_', '.');           // Sales_SalesOrderHeader -> Sales.SalesOrderHeader
  const store = { get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
                  set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} } };

  views.forEach(v => {
    const svg = v.querySelector('svg');
    const vb = svg.viewBox.baseVal;
    const base = { x: vb.x, y: vb.y, w: vb.width, h: vb.height };
    const nodes = new Map();
    svg.querySelectorAll('g.node').forEach(g => nodes.set(g.querySelector('title').textContent.trim(), g));
    const edges = [...svg.querySelectorAll('g.edge')].map(g => {
      const [a, b] = g.querySelector('title').textContent.split('->').map(s => s.split(':')[0].trim());
      return { g, a, b };
    });
    state.set(v.id, { svg, base, cur: { ...base }, nodes, edges, selected: null });
  });

  const current = () => state.get(select.value);
  const apply = s => s.svg.setAttribute('viewBox', `${s.cur.x} ${s.cur.y} ${s.cur.w} ${s.cur.h}`);
  const toUser = (s, cx, cy) => { const p = s.svg.createSVGPoint(); p.x = cx; p.y = cy; return p.matrixTransform(s.svg.getScreenCTM().inverse()); };

  function zoomAt(s, cx, cy, f) {
    const minW = s.base.w / 60, maxW = s.base.w * 1.4;
    f = Math.min(Math.max(f, s.cur.w / maxW), s.cur.w / minW);
    const p = toUser(s, cx, cy), c = s.cur;
    c.x = p.x - (p.x - c.x) / f; c.y = p.y - (p.y - c.y) / f; c.w /= f; c.h /= f;
    apply(s);
  }
  const center = () => { const r = stage.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  const fit = s => { s.cur = { ...s.base }; apply(s); };

  function frameSelection(s) {
    // encuadra la tabla seleccionada junto con las tablas con las que se relaciona
    const gs = [...s.svg.querySelectorAll('g.node.on, g.node.near')];
    if (!gs.length) return;
    let x1 = Infinity, y1 = Infinity, x2 = -Infinity, y2 = -Infinity;
    gs.forEach(g => {
      const r = g.getBoundingClientRect(), a = toUser(s, r.left, r.top), b = toUser(s, r.right, r.bottom);
      x1 = Math.min(x1, a.x); y1 = Math.min(y1, a.y); x2 = Math.max(x2, b.x); y2 = Math.max(y2, b.y);
    });
    const st = stage.getBoundingClientRect(), pad = 0.18;
    let w = Math.max((x2 - x1) * (1 + 2 * pad), s.base.w / 14), h = Math.max((y2 - y1) * (1 + 2 * pad), 1);
    if (w / h < st.width / st.height) w = h * st.width / st.height; else h = w * st.height / st.width;
    const cx = (x1 + x2) / 2, cy = (y1 + y2) / 2;
    s.cur = { x: cx - w / 2, y: cy - h / 2, w, h }; apply(s);
  }

  function selectNode(s, id) {
    s.svg.querySelectorAll('.on, .near').forEach(e => e.classList.remove('on', 'near'));
    s.selected = id;
    if (!id) { s.svg.classList.remove('dim'); chip.hidden = true; return; }
    const g = s.nodes.get(id); if (!g) return;
    g.classList.add('on');
    let out = 0, inn = 0;
    s.edges.forEach(e => {
      if (e.a !== id && e.b !== id) return;
      e.g.classList.add('on');
      const other = e.a === id ? e.b : e.a;
      s.nodes.get(other)?.classList.add('near');
      if (e.a === id) out++; else inn++;
    });
    s.svg.classList.add('dim');
    document.getElementById('chipName').textContent = nameOf(id);
    document.getElementById('chipInfo').textContent =
      `· apunta a ${out} ${out === 1 ? 'tabla' : 'tablas'} · ${inn} ${inn === 1 ? 'tabla apunta' : 'tablas apuntan'} a ella`;
    chip.hidden = false;
  }

  function showView(id) {
    if (!state.has(id)) id = 'general';
    select.value = id;
    views.forEach(v => { v.hidden = v.id !== id; });
    const s = current();
    datalist.replaceChildren(...[...s.nodes.keys()].sort().map(k => { const o = document.createElement('option'); o.value = nameOf(k); return o; }));
    chip.hidden = !s.selected;
    if (s.selected) selectNode(s, s.selected);
    store.set('aw-view', id);
  }

  select.addEventListener('change', () => { showView(select.value); history.replaceState(null, '', '#' + select.value); });

  function runSearch() {
    const q = search.value.trim().toLowerCase().replace(/\s+/g, '');
    notfound.textContent = '';
    if (!q) return;
    const s = current();
    const keys = [...s.nodes.keys()];
    const hit = keys.find(k => nameOf(k).toLowerCase() === q || k.toLowerCase() === q)
             || keys.find(k => k.toLowerCase().split('_').pop() === q)
             || keys.find(k => nameOf(k).toLowerCase().includes(q));
    if (!hit) { notfound.textContent = 'No está en este diagrama'; return; }
    selectNode(s, hit); frameSelection(s);
  }
  search.addEventListener('change', runSearch);
  search.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); runSearch(); } });

  document.getElementById('zin').addEventListener('click', () => zoomAt(current(), ...center(), 1.4));
  document.getElementById('zout').addEventListener('click', () => zoomAt(current(), ...center(), 1 / 1.4));
  document.getElementById('zfit').addEventListener('click', () => fit(current()));
  document.getElementById('chipClose').addEventListener('click', () => selectNode(current(), null));

  stage.addEventListener('wheel', e => {
    e.preventDefault();
    const k = e.ctrlKey ? 0.012 : 0.0018;
    zoomAt(current(), e.clientX, e.clientY, Math.exp(-e.deltaY * k));
  }, { passive: false });

  const pointers = new Map();
  let moved = 0, pinch = null;
  stage.addEventListener('pointerdown', e => {
    if (e.target.closest('button, details, .chip')) return;
    stage.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    moved = 0; stage.classList.add('dragging');
    if (pointers.size === 2) { const [p, q] = [...pointers.values()]; pinch = Math.hypot(p.x - q.x, p.y - q.y); }
  });
  stage.addEventListener('pointermove', e => {
    if (!pointers.has(e.pointerId)) return;
    const s = current(), prev = pointers.get(e.pointerId);
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pointers.size === 2) {
      const [p, q] = [...pointers.values()], d = Math.hypot(p.x - q.x, p.y - q.y);
      if (pinch) zoomAt(s, (p.x + q.x) / 2, (p.y + q.y) / 2, d / pinch);
      pinch = d; moved += 10; return;
    }
    const dx = e.clientX - prev.x, dy = e.clientY - prev.y, k = s.svg.getScreenCTM().a;
    moved += Math.abs(dx) + Math.abs(dy);
    s.cur.x -= dx / k; s.cur.y -= dy / k; apply(s);
  });
  function endPointer(e) {
    if (!pointers.has(e.pointerId)) return;
    pointers.delete(e.pointerId);
    if (pointers.size < 2) pinch = null;
    if (pointers.size === 0) {
      stage.classList.remove('dragging');
      if (moved < 5) {
        const s = current();
        const hit = document.elementsFromPoint(e.clientX, e.clientY).find(el => el.closest && el.closest('g.node'));
        const g = hit && hit.closest('g.node');
        selectNode(s, g ? g.querySelector('title').textContent.trim() : null);
      }
    }
  }
  stage.addEventListener('pointerup', endPointer);
  stage.addEventListener('pointercancel', endPointer);
  stage.addEventListener('dblclick', e => { if (!e.target.closest('button, details, .chip')) zoomAt(current(), e.clientX, e.clientY, 1.8); });

  stage.addEventListener('keydown', e => {
    const s = current(), step = s.cur.w * 0.1;
    const moves = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] };
    if (moves[e.key]) { s.cur.x += moves[e.key][0]; s.cur.y += moves[e.key][1]; apply(s); e.preventDefault(); }
    else if (e.key === '+' || e.key === '=') zoomAt(s, ...center(), 1.3);
    else if (e.key === '-') zoomAt(s, ...center(), 1 / 1.3);
    else if (e.key === '0') fit(s);
    else if (e.key === 'Escape') selectNode(s, null);
  });

  if (window.innerWidth < 640) document.getElementById('legend').open = false;
  const fromHash = location.hash.replace('#', '');
  showView(state.has(fromHash) ? fromHash : (store.get('aw-view') || 'general'));
})();
</script>
"""

DOC_HEAD = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
"""


def main():
    views, options = [], []
    for vid, stem, label in VIEWS:
        svg = clean_svg(DIAG / f"{stem}.svg", vid, label)
        views.append(f'<div class="view" id="{vid}" hidden>{svg}</div>')
        options.append(f'<option value="{vid}">{label}</option>')
    page = PAGE.replace("__OPTIONS__", "".join(options)).replace("__VIEWS__", "\n".join(views))
    head, body = page.split("</style>", 1)
    full = DOC_HEAD + head + "</style>\n</head>\n<body>" + body + "</body>\n</html>\n"
    out = ROOT / "docs" / "diagrama_interactivo.html"
    out.write_text(full, encoding="utf-8")
    print(f"{out.relative_to(ROOT)} ({out.stat().st_size / 1024:,.0f} KB)")
    if len(sys.argv) > 1:
        frag = Path(sys.argv[1])
        frag.write_text(page, encoding="utf-8")
        print(f"{frag} ({frag.stat().st_size / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
