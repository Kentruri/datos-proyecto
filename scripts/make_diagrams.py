#!/usr/bin/env python
"""Genera diagramas (Graphviz) a partir de los metadatos JSON extraídos con
extract_schema.py / extract_pg_schema.py.

    python scripts/make_diagrams.py oltp   # modelo relacional AdventureWorks2025
    python scripts/make_diagrams.py dw     # modelo dimensional AdventureWorksDW2025
    python scripts/make_diagrams.py dm     # datamarts construidos por el ETL (PostgreSQL)

Salida: diagrams/*.dot, *.svg, *.pdf, *.png
"""
from __future__ import annotations

import html
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
META = ROOT / "docs" / "metadata"
OUT = ROOT / "diagrams"

SCHEMA_COLORS = {  # cabecera, fondo
    "HumanResources": ("#c0392b", "#fdecea"),
    "Person":         ("#8e44ad", "#f4ecf7"),
    "Production":     ("#1e8449", "#e9f7ef"),
    "Purchasing":     ("#d68910", "#fef5e7"),
    "Sales":          ("#2471a3", "#eaf2f8"),
    "dbo":            ("#5d6d7e", "#f2f3f4"),
    "fact":           ("#b9770e", "#fdf2e9"),
    "dim":            ("#1a5276", "#eaf2f8"),
    "other":          ("#5d6d7e", "#f2f3f4"),
    "datamart":       ("#117864", "#e8f8f5"),
}


# ----------------------------------------------------------------------------
# utilidades
# ----------------------------------------------------------------------------
def fmt_type(c: dict) -> str:
    """Representación legible del tipo de una columna (SQL Server o PostgreSQL)."""
    t = (c.get("system_type") or c.get("type") or "").lower()
    ml, p, s = c.get("max_length"), c.get("precision"), c.get("scale")
    if c.get("engine") == "postgres":
        return c["type"]
    if t in ("nvarchar", "nchar"):
        return f"{t}({'max' if ml == -1 else ml // 2})"
    if t in ("varchar", "char", "varbinary", "binary"):
        return f"{t}({'max' if ml == -1 else ml})"
    if t in ("decimal", "numeric"):
        return f"{t}({p},{s})"
    if t in ("datetime2", "time", "datetimeoffset") and s not in (None, 7):
        return f"{t}({s})"
    return t


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def node_id(full_name: str) -> str:
    return full_name.replace(".", "_").replace(" ", "_")


def table_label(t: dict, colors: tuple[str, str], detailed: bool = True, title: str | None = None,
                only: set[str] | None = None) -> str:
    """Etiqueta HTML de una tabla. only = conjunto de columnas a mostrar (p. ej. solo las llaves)."""
    head, bg = colors
    pk_cols = set((t.get("primary_key") or {}).get("columns", []))
    fk_cols = {c for f in t.get("foreign_keys", []) for c in f["columns"]}
    title = title or t["full_name"]
    rows = [f'<TR><TD COLSPAN="3" BGCOLOR="{head}" ALIGN="CENTER"><FONT COLOR="white"><B>{esc(title)}</B></FONT></TD></TR>']
    if detailed:
        for c in t["columns"]:
            if only is not None and c["name"] not in only:
                continue
            key = ("PK" if c["name"] in pk_cols else "") + (",FK" if c["name"] in fk_cols else "")
            key = key.strip(",")
            name = f"<B>{esc(c['name'])}</B>" if key else esc(c["name"])
            null = "" if c["nullable"] else " NN"
            rows.append(
                f'<TR><TD PORT="{esc(c["name"])}" ALIGN="LEFT" BGCOLOR="{bg}">{name}</TD>'
                f'<TD ALIGN="LEFT" BGCOLOR="{bg}"><FONT POINT-SIZE="9">{esc(fmt_type(c))}{null}</FONT></TD>'
                f'<TD ALIGN="LEFT" BGCOLOR="{bg}">{f"<FONT POINT-SIZE={chr(34)}9{chr(34)} COLOR={chr(34)}{head}{chr(34)}><B>{key}</B></FONT>" if key else ""}</TD></TR>'
            )
        if only is not None:
            hidden = len(t["columns"]) - sum(1 for c in t["columns"] if c["name"] in only)
            rows.append(f'<TR><TD COLSPAN="3" BGCOLOR="white" ALIGN="LEFT"><FONT POINT-SIZE="8" COLOR="#666666">'
                        f'+ {hidden} {"columna" if hidden == 1 else "columnas"} más · '
                        f'{t.get("row_count", 0):,} {"fila" if t.get("row_count", 0) == 1 else "filas"}'.replace(",", ".") + '</FONT></TD></TR>')
    else:
        rows.append(f'<TR><TD COLSPAN="3" BGCOLOR="{bg}"><FONT POINT-SIZE="9">{t.get("row_count", 0):,} filas · {len(t["columns"])} cols</FONT></TD></TR>')
    return '<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">' + "".join(rows) + "</TABLE>>"


def classify(t: dict) -> str:
    n = t["name"].lower()
    if n.startswith("fact"):
        return "fact"
    if n.startswith("dim"):
        return "dim"
    return t["schema"] if t["schema"] in SCHEMA_COLORS else "other"


def render(dot_src: str, stem: str, engine: str = "dot", png: bool = True, dpi: int = 200):
    OUT.mkdir(exist_ok=True)
    dot_path = OUT / f"{stem}.dot"
    dot_path.write_text(dot_src, encoding="utf-8")
    formats = ["svg", "pdf"] + (["png"] if png else [])
    for fmt in formats:
        out = OUT / f"{stem}.{fmt}"
        args = [engine, f"-T{fmt}", "-o", str(out), str(dot_path)]
        if fmt == "png":
            args.insert(1, f"-Gdpi={dpi}")
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"   ! {stem}.{fmt}: {r.stderr.strip()[:200]}")
    print(f"   {stem}: {', '.join(formats)}")


def graph_header(title: str, rankdir: str = "LR", extra: str = "") -> str:
    return f"""digraph "{title}" {{
  graph [rankdir={rankdir}, fontname="Helvetica", fontsize=20, labelloc=t, label=<<B>{esc(title)}</B>>,
         splines=true, nodesep=0.35, ranksep=1.0, pad=0.4, overlap=false, concentrate=false {extra}];
  node  [shape=plain, fontname="Helvetica", fontsize=10];
  edge  [fontname="Helvetica", fontsize=8, color="#555555", arrowhead=tee, arrowtail=crow, dir=both, arrowsize=0.8];  // pata de gallo en el hijo (lado muchos), barra en el padre (lado uno)
"""


def fk_edges(tables: list[dict], included: set[str], with_ports: bool = True, ghost_ok: bool = True) -> tuple[list[str], set[str]]:
    """Aristas FK (hijo -> padre). Devuelve aristas y tablas 'fantasma' referenciadas fuera del conjunto."""
    edges, ghosts = [], set()
    for t in tables:
        if t["full_name"] not in included:
            continue
        for f in t["foreign_keys"]:
            ref = f["ref_table"]
            if ref not in included:
                if not ghost_ok:
                    continue
                ghosts.add(ref)
            src = node_id(t["full_name"]); dst = node_id(ref)
            if with_ports and ref in included:
                src += f':"{f["columns"][0]}"'; dst += f':"{f["ref_columns"][0]}"'
            elif with_ports:
                src += f':"{f["columns"][0]}"'
            style = ' [style=dashed, color="#999999"]' if ref not in included else ""
            edges.append(f'  {src} -> {dst}{style};')
    return edges, ghosts


# ----------------------------------------------------------------------------
# generadores
# ----------------------------------------------------------------------------
def diagram_overview(meta: dict, stem: str, title: str, cluster_by_schema: bool = True, engine: str = "dot"):
    """Todas las tablas (solo nombre + nº filas) agrupadas por esquema."""
    tables = meta["tables"]
    included = {t["full_name"] for t in tables}
    src = graph_header(title, extra=", ranksep=1.4, nodesep=0.25")
    groups = defaultdict(list)
    for t in tables:
        groups[classify(t)].append(t)
    for g, ts in groups.items():
        head, bg = SCHEMA_COLORS[g]
        if cluster_by_schema:
            src += f'  subgraph "cluster_{g}" {{ label=<<B>{esc(g)}</B>>; style="rounded,filled"; fillcolor="{bg}"; color="{head}"; fontsize=16;\n'
        for t in ts:
            src += f'    {node_id(t["full_name"])} [label={table_label(t, SCHEMA_COLORS[g], detailed=False)}];\n'
        if cluster_by_schema:
            src += "  }\n"
    edges, _ = fk_edges(tables, included, with_ports=False)
    src += "\n".join(edges) + "\n}\n"
    render(src, stem, engine=engine)


def diagram_keys(meta: dict, stem: str, title: str):
    """Modelo completo por esquema mostrando, en cada tabla, las columnas que forman llaves (PK y FK)."""
    tables = meta["tables"]
    included = {t["full_name"] for t in tables}
    referenced = {}
    for t in tables:
        for f in t["foreign_keys"]:
            referenced.setdefault(f["ref_table"], set()).update(f["ref_columns"])
    src = graph_header(title, extra=", ranksep=1.2, nodesep=0.25, newrank=true")
    groups = defaultdict(list)
    for t in tables:
        groups[classify(t)].append(t)
    for g, ts in groups.items():
        head, bg = SCHEMA_COLORS[g]
        src += f'  subgraph "cluster_{g}" {{ label=<<B>{esc(g)}</B>>; style="rounded,filled"; fillcolor="{bg}"; color="{head}"; fontsize=18;\n'
        for t in ts:
            keys = set((t.get("primary_key") or {}).get("columns", []))
            keys |= {c for f in t["foreign_keys"] for c in f["columns"]}
            keys |= referenced.get(t["full_name"], set())
            src += f'    {node_id(t["full_name"])} [label={table_label(t, (head, "white"), only=keys)}];\n'
        src += "  }\n"
    edges, _ = fk_edges(tables, included)
    src += "\n".join(edges) + "\n}\n"
    render(src, stem, dpi=170)


def diagram_schema(meta: dict, schema: str, stem: str, title: str):
    """Tablas de un esquema con todas sus columnas; referencias externas como nodos fantasma."""
    tables = [t for t in meta["tables"] if t["schema"] == schema]
    included = {t["full_name"] for t in tables}
    src = graph_header(title)
    for t in tables:
        src += f'  {node_id(t["full_name"])} [label={table_label(t, SCHEMA_COLORS.get(schema, SCHEMA_COLORS["other"]))}];\n'
    edges, ghosts = fk_edges(tables, included)
    for g in sorted(ghosts):
        gs = g.split(".")[0]
        head, bg = SCHEMA_COLORS.get(gs, SCHEMA_COLORS["other"])
        src += f'  {node_id(g)} [shape=box, style="rounded,dashed,filled", fillcolor="{bg}", color="{head}", label="{esc(g)}"];\n'
    src += "\n".join(edges) + "\n}\n"
    render(src, stem)


def diagram_full(meta: dict, stem: str, title: str):
    """Todas las tablas con columnas (diagrama grande; SVG/PDF)."""
    tables = meta["tables"]
    included = {t["full_name"] for t in tables}
    src = graph_header(title, extra=", ranksep=2.0")
    groups = defaultdict(list)
    for t in tables:
        groups[classify(t)].append(t)
    for g, ts in groups.items():
        head, bg = SCHEMA_COLORS[g]
        src += f'  subgraph "cluster_{g}" {{ label=<<B>{esc(g)}</B>>; style="rounded"; color="{head}"; fontsize=18;\n'
        for t in ts:
            src += f'    {node_id(t["full_name"])} [label={table_label(t, SCHEMA_COLORS[g])}];\n'
        src += "  }\n"
    edges, _ = fk_edges(tables, included)
    src += "\n".join(edges) + "\n}\n"
    render(src, stem, png=False)


def diagram_star(meta: dict, fact_name: str, stem: str, title: str, extra_dims: list[str] | None = None):
    """Esquema estrella: la tabla de hechos al centro; dimensiones repartidas a izquierda y derecha."""
    by_name = {t["full_name"]: t for t in meta["tables"]}
    fact = by_name[fact_name]
    dims = sorted({f["ref_table"] for f in fact["foreign_keys"]} | set(extra_dims or []))
    # dimensiones "copo de nieve" (referenciadas por otras dimensiones de la estrella)
    snow_dims = sorted({f["ref_table"] for d in dims for f in by_name[d]["foreign_keys"]
                        if f["ref_table"] not in dims and f["ref_table"] != fact_name and f["ref_table"] in by_name})
    src = graph_header(title, extra=", ranksep=1.6, nodesep=0.4")
    src += f'  {node_id(fact_name)} [label={table_label(fact, SCHEMA_COLORS["fact"])}];\n'
    for d in dims + snow_dims:
        src += f'  {node_id(d)} [label={table_label(by_name[d], SCHEMA_COLORS["dim"])}];\n'
    left = set(dims[: (len(dims) + 1) // 2])
    seen = set()
    for f in fact["foreign_keys"]:
        key = (f["ref_table"], f["columns"][0])
        if key in seen or f["ref_table"] not in by_name:
            continue
        seen.add(key)
        src_port = f'{node_id(fact_name)}:"{f["columns"][0]}"'
        dst_port = f'{node_id(f["ref_table"])}:"{f["ref_columns"][0]}"'
        if f["ref_table"] in left:   # se dibuja invertida para que dot la ubique a la izquierda
            src += f'  {dst_port} -> {src_port} [dir=both, arrowtail=tee, arrowhead=crow];\n'
        else:
            src += f'  {src_port} -> {dst_port};\n'
    for d in dims:
        for f in by_name[d]["foreign_keys"]:
            if f["ref_table"] in dims or f["ref_table"] in snow_dims:
                src += (f'  {node_id(d)}:"{f["columns"][0]}" -> {node_id(f["ref_table"])}:"{f["ref_columns"][0]}"'
                        f' [style=dashed];\n')
    src += "}\n"
    render(src, stem)


def diagram_bus(meta: dict, stem: str, title: str):
    """Matriz de bus dimensional: hechos vs dimensiones (nodos simples)."""
    tables = meta["tables"]
    facts = [t for t in tables if classify(t) == "fact"]
    dims = [t for t in tables if classify(t) == "dim"]
    src = f"""digraph "{title}" {{
  graph [rankdir=LR, fontname="Helvetica", fontsize=20, labelloc=t, label=<<B>{esc(title)}</B>>, ranksep=3.0, nodesep=0.3, splines=true, pad=0.4];
  node  [fontname="Helvetica", fontsize=11, style="filled,rounded", shape=box];
  edge  [color="#777777", arrowhead=none];
  {{ rank=same; """ + " ".join(node_id(t["full_name"]) for t in facts) + " }\n"
    for t in facts:
        src += f'  {node_id(t["full_name"])} [fillcolor="{SCHEMA_COLORS["fact"][1]}", color="{SCHEMA_COLORS["fact"][0]}", label="{esc(t["name"])}\\n{t["row_count"]:,} filas"];\n'
    for t in dims:
        src += f'  {node_id(t["full_name"])} [fillcolor="{SCHEMA_COLORS["dim"][1]}", color="{SCHEMA_COLORS["dim"][0]}", label="{esc(t["name"])}\\n{t["row_count"]:,} filas"];\n'
    seen = set()
    for t in facts + dims:
        for f in t["foreign_keys"]:
            key = (t["full_name"], f["ref_table"])
            if key in seen:
                continue
            seen.add(key)
            style = ' [style=dashed]' if classify(t) == "dim" else ""
            src += f'  {node_id(t["full_name"])} -> {node_id(f["ref_table"])}{style};\n'
    src += "}\n"
    render(src, stem)


# ----------------------------------------------------------------------------
def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "oltp"
    if which == "oltp":
        meta = json.loads((META / "AdventureWorks2025.json").read_text())
        print("Modelo relacional AdventureWorks2025 (OLTP)")
        diagram_overview(meta, "oltp_00_vision_general", "AdventureWorks2025 (OLTP) - Vista general por esquema")
        for i, sch in enumerate(sorted({t["schema"] for t in meta["tables"]}), 1):
            diagram_schema(meta, sch, f"oltp_{i:02d}_{sch}", f"AdventureWorks2025 - Esquema {sch}")
        diagram_full(meta, "oltp_99_completo", "AdventureWorks2025 (OLTP) - Modelo relacional completo")
    elif which == "dw":
        meta = json.loads((META / "AdventureWorksDW2025.json").read_text())
        print("Modelo dimensional AdventureWorksDW2025")
        diagram_bus(meta, "dw_00_bus_hechos_dimensiones", "AdventureWorksDW2025 - Hechos y dimensiones")
        facts = [t["full_name"] for t in meta["tables"] if classify(t) == "fact"]
        for i, f in enumerate(sorted(facts), 1):
            diagram_star(meta, f, f"dw_{i:02d}_estrella_{f.split('.')[1]}", f"AdventureWorksDW2025 - Estrella {f.split('.')[1]}")
        diagram_full(meta, "dw_99_completo", "AdventureWorksDW2025 - Modelo dimensional completo")
    elif which == "dm":
        meta = json.loads((META / "aw_datamart.json").read_text())
        print("Datamarts construidos por el ETL (PostgreSQL)")
        diagram_bus(meta, "dm_00_bus_hechos_dimensiones", "Datamarts Internet Sales y Reseller Sales - Hechos y dimensiones")
        facts = [t["full_name"] for t in meta["tables"] if classify(t) == "fact"]
        for i, f in enumerate(sorted(facts), 1):
            diagram_star(meta, f, f"dm_{i:02d}_estrella_{f.split('.')[1]}", f"Datamart - Estrella {f.split('.')[1]}")
        diagram_full(meta, "dm_99_completo", "Datamarts - Modelo dimensional completo")
    elif which == "pgdw":
        meta = json.loads((META / "adventureworks_dw.json").read_text())
        print("Bodega migrada a PostgreSQL (adventureworks_dw)")
        diagram_bus(meta, "pg_00_bus_adventureworks_dw", "adventureworks_dw (PostgreSQL) - Hechos y dimensiones después de la migración")
    else:
        sys.exit("uso: make_diagrams.py oltp|dw|dm|pgdw")


if __name__ == "__main__":
    main()
